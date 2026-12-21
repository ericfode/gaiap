"""Check the ecdysis export, the register of its accounts, the oracle's books and the reference importer."""

import copy
import json
import random
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "examples/ecdysis"
sys.path.insert(0, str(HERE / "reference"))

from events import convert
from export import Refused, read

COLUMNS = json.loads((HERE / "columns.json").read_text())
REGISTER = json.loads((HERE / "accounts.json").read_text())
STORY = HERE / "lantern/rows.ndjson"
LATER = HERE / "lantern/second-hour.ndjson"
RULES = HERE / "every-rule/rows.ndjson"
WORLDS = (STORY, LATER, RULES)
HOUR = 3_600_000
DAY = 24 * HOUR
START = 1_800_000_000_000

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
    "asset:cash": 606305, "asset:restricted": 2000, "asset:advance": 2500, "asset:stock": 25133, "asset:plant": 2040600,
    "equity:opening": -2626100, "equity:contributed": -10000, "equity:unidentified": -238,
    "revenue:goods": -22000, "revenue:service": -9700, "revenue:recovery": -20000,
    "expense:goods": 5884, "expense:fuel": 240, "expense:upkeep": 2248, "expense:fee": 645, "expense:aid": 983, "expense:premium": 1500,
}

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
    return summed(tables, "before_scaled", "within_scaled")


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


def held_by_ecdysis(tables):
    cells = Counter()
    for (unit, account), amount in closing(tables).items():
        row = rule(account, unit)
        names = re.fullmatch(re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>[^:]+)", re.escape(row["account"])), account).groupdict()
        place, lot = ((row.get(key) or "").format_map(defaultdict(lambda: "?", names)) or None for key in ("place", "lot"))
        if row["role"] in ("cash", "goods", "escrow", "claim") and not account.startswith("stock:self_transfer:"):
            cells[unit, folded(None if lot else place, lot)] += amount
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


class Books(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def booked(self, tables, entity="lantern"):
        events, policy, left_out = convert(tables, entity)
        (self.folder / "events.ndjson").write_text("".join(json.dumps(event) + "\n" for event in events))
        (self.folder / "policy.json").write_text(json.dumps(policy))
        (self.folder / "journal.ndjson").write_text(needs(self, "book", self.folder / "events.ndjson", self.folder / "policy.json"))
        return read_lines(self.folder / "journal.ndjson"), left_out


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
            self.assertEqual(summed(tables, "before_scaled", "within_scaled", "after_scaled"), some(evidenced), path.name)

    def test_the_second_hour_opens_where_the_first_one_ends(self):
        first, second = read(STORY), read(LATER)
        cut = int(second["export"][0]["from_ms"])
        sums = Counter(summed(first, "before_scaled"))
        for row in first["postings"]:
            if int(row["at_ms"]) < cut:
                sums[row["unit"], row["account_id"]] += int(row["delta_scaled"])
        self.assertEqual(some(sums), summed(second, "before_scaled"))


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
        events, policy, left_out = convert(read(STORY), "lantern")
        self.assertEqual("".join(json.dumps(event, separators=(",", ":")) + "\n" for event in events), (HERE / "lantern/events.ndjson").read_text())
        self.assertEqual(json.dumps(policy, indent=1) + "\n", (HERE / "lantern/policy.json").read_text())
        self.assertEqual(json.dumps(left_out, indent=1) + "\n", (HERE / "lantern/left-out.json").read_text())

    def test_the_order_of_rows_that_say_when_they_happened_does_not_matter(self):
        tables = read(STORY)
        shuffled = copy.deepcopy(tables)
        for name in ("events", "game_facts", "accounts", "balances", "orders", "audit_actions"):
            random.Random(7).shuffle(shuffled[name])
        self.assertEqual(convert(shuffled, "lantern"), convert(tables, "lantern"))

    def test_the_importer_reads_only_the_documented_fields_of_a_document(self):
        for path in WORLDS:
            tables = read(path)
            bare = copy.deepcopy(tables)
            for where, listed in COLUMNS["documents"].items():
                table, column = where.split(".")
                for row in bare[table]:
                    row[column] = kept(row[column], {*listed["frame"], *listed["fields"]} or row[column])
            self.assertEqual(convert(bare, "lantern"), convert(tables, "lantern"), path.name)

    def test_the_story_books_to_the_amounts_worked_out_by_hand(self):
        journal, _ = self.booked(read(STORY))
        self.assertEqual(classes(journal), GAIAP)

    def test_the_story_closes_with_every_check_and_the_result_worked_out_by_hand(self):
        self.booked(read(STORY))
        statement = json.loads(needs(self, "close", self.folder / "journal.ndjson", self.folder / "policy.json"))
        self.assertEqual([check["id"] for check in statement["checks"] if not check["holds"]], [])
        self.assertEqual(statement["result"]["net"], "40200")

    def test_gaiap_holds_what_ecdysis_holds(self):
        for path in (STORY, LATER):
            tables = read(path)
            journal, left_out = self.booked(tables)
            self.assertEqual(held_by_gaiap(journal, left_out), held_by_ecdysis(tables), path.name)

    def test_money_and_goods_agree_for_every_rule(self):
        tables = read(RULES)
        journal, left_out = self.booked(tables)
        have, want = held_by_gaiap(journal, left_out), held_by_ecdysis(tables)
        for kind in ("wallet:", "treasury", "prior-cash", "hold:", "tank:", "locker:", "bunker:", "aurora", "bids:", "asks:", "tax"):
            self.assertEqual({key: amount for key, amount in have.items() if key[1].startswith(kind)},
                             {key: amount for key, amount in want.items() if key[1].startswith(kind)}, kind)

    def test_what_ecdysis_holds_back_is_listed(self):
        self.assertEqual(convert(read(STORY), "lantern")[2]["held_back"], [])
        self.assertEqual(convert(read(RULES), "lantern")[2]["held_back"], [
            {"account": "asset:faction_treasury", "reserved": "20000", "floor": "100000"},
            {"account": "stock:lockbox:aurora:water", "reserved": "0", "floor": "40"},
        ])

    def test_an_exchange_trade_between_own_pilots_is_a_move_and_keeps_its_price(self):
        world = World(["pilot-1", "pilot-2"], 5000)
        world.fact("pilot-1", "command", world.command("spacemolt", "mine"), [
            ("stock:pilot_cargo:pilot-1:water", "revenue:extraction_volume:water", "item:water", 5, "cash_realized")])
        world.fact("pilot-1", "command", world.command("spacemolt", "sell", item_id="water", quantity_sold=2, counterpartyPilotId="pilot-2"), [
            ("asset:pilot_wallet:pilot-1", "revenue:market_sale", "cr", 1400, "cash_realized"),
            ("expense:cogs_volume:water", "stock:pilot_cargo:pilot-1:water", "item:water", 2, "cash_realized")])
        world.fact("pilot-2", "command", world.command("spacemolt", "buy", item_id="water", quantity=2, counterpartyPilotId="pilot-1"), [
            ("expense:market_purchase", "asset:pilot_wallet:pilot-2", "cr", 1400, "cash_realized"),
            ("stock:pilot_cargo:pilot-2:water", "revenue:purchase_volume:water", "item:water", 2, "cash_realized")])
        journal, left_out = self.booked(world.tables())
        self.assertEqual(held_by_gaiap(journal, left_out), some(world.held))
        self.assertEqual(classes(journal), {"asset:cash": 10_000, "equity:opening": -10_000})
        self.assertEqual(left_out["own_fills"], [{"event": "postgres:5/give/postgres:4", "place": "aurora", "amount": "1400"}])

    def test_our_own_prices_do_not_count(self):
        _, policy, left_out = convert(read(RULES), "lantern")
        found = [(one["item"], one["side"], one["price"], one["depth"], one["atMs"]) for one in policy["quotes"]]
        self.assertEqual(found, [
            ("ore", "ask", "300", "100", "1800000000000"), ("ore", "bid", "200", "100", "1800000000000"),
            ("steel", "ask", "3400", "100", "1800000000000"), ("steel", "bid", "3000", "100", "1800000000000"),
            ("water", "ask", "1800", "40", "1800002150000"), ("water", "ask", "1500", "300", "1800002150000"),
            ("water", "bid", "1400", "200", "1800002150000"), ("water", "bid", "1500", "5", "1800002150000"),
        ])
        self.assertEqual({one["standing"]: one["levels"] for one in left_out["price_levels"]},
                         {"ours": "1", "cut-short": "1", "station": "1", "named": "1", "unnamed": "6"})

    def test_random_worlds_hold_the_same_money_and_goods(self):
        for seed in range(60):
            world = Random(seed)
            tables = world.tables()
            journal, left_out = self.booked(tables)
            with self.subTest(seed=seed):
                self.assertEqual(held_by_gaiap(journal, left_out), some(world.held))
                self.assertGreaterEqual(len(counted(journal)), len(world.pilots))
                self.assertEqual(disagreed(journal), {})
                sums = classes(journal)
                for code, amount in world.results.items():
                    self.assertEqual(sums.get(code, 0), amount, code)
                costs = sum(sums.get(code, 0) for code in ("asset:stock", "expense:goods", "expense:fuel", "expense:loss"))
                self.assertEqual(costs - world.spent, -sums.get("equity:unidentified", 0) - world.found)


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
        for refunded, used in ((None, 286 + 188), ("7", 286 + 14 + 186)):
            world = World(["pilot-1"], 5000)
            world.insure("pilot-1", 1000)
            world.at += 2 * DAY
            world.insure("pilot-1", 600, **({} if refunded is None else {"refunded": int(refunded)}))
            world.at += DAY + HOUR
            world.drift("pilot-1", 1)
            sums = self.after(world)
            self.assertEqual((sums["expense:premium"], sums["asset:advance"]), (used, 1600 - used))

    def test_a_loss_ends_the_policy_of_that_ship_only(self):
        for switched, used in ((False, 1000), (True, 143)):
            world = World(["pilot-1"], 50_000)
            world.insure("pilot-1", 1000)
            if switched:
                world.fact("pilot-1", "command", world.command("spacemolt_ship", "switch_ship", active_ship_id="ship-2", stored_ship_id="ship-1"), [])
            world.at += DAY
            world.lose("pilot-1", 300)
            self.assertEqual(self.after(world)["expense:premium"], used)

    def test_a_bought_ship_is_lost_at_its_cost_when_its_pilot_flew_it(self):
        for flown, lost in (("ship-2", 9000), ("ship-3", 0)):
            world = World(["pilot-1"], 50_000)
            world.fact("pilot-1", "command", world.command("spacemolt_ship", "buy_listed_ship", ship_id="ship-2", seller="vega-trader"), [
                ("expense:market_purchase", "asset:pilot_wallet:pilot-1", "cr", 9000, "cash_realized")])
            world.fact("pilot-1", "command", world.command("spacemolt_ship", "switch_ship", active_ship_id=flown), [])
            world.lose("pilot-1", 300)
            sums = self.after(world)
            self.assertEqual((sums.get("expense:loss", 0), sums.get("asset:plant", 0)), (lost, 9000 - lost))

    def test_a_wallet_lifted_to_the_floor_is_help_and_not_insurance(self):
        for cash, change, died, want in (
            (4800, 5200, None, {"revenue:grant": -5200}),
            (4800, 6000, None, {"revenue:recovery": -6000}),
            (4800, 5200, {"insurancePayout": 30, "cloneCost": 0}, {"revenue:recovery": -3000, "revenue:grant": -2200}),
            (4800, 5200, {"insurancePayout": 0, "cloneCost": 5}, {"revenue:grant": -5700, "expense:loss": 500}),
            (20_000, 25_000, {"insurancePayout": 250, "cloneCost": 0}, {"revenue:recovery": -25_000}),
            (20_000, 24_000, {"insurancePayout": 250, "cloneCost": 0}, {"revenue:recovery": -25_000, "equity:unidentified": 1000}),
            (20_000, -700, {"insurancePayout": 0, "cloneCost": 5, "selfDestructFee": 2}, {"expense:loss": 700}),
        ):
            world = World(["pilot-1"], cash)
            world.lose("pilot-1", change, died)
            sums = self.after(world)
            self.assertEqual({code: amount for code, amount in sums.items() if not code.startswith("asset:") and code != "equity:opening"}, want)


class Counts(Books):
    def events(self, tables, kind):
        return {event["id"]: event for event in convert(tables, "lantern")[0] if event["kind"] == kind}

    def test_counts_agree_with_the_books_and_find_what_ecdysis_never_books(self):
        more = {("postgres:207/count/v2", "item:ore", "aurora"): 7, ("postgres:207/count/v2", "item:steel", "aurora"): 2}
        for path, found in ((STORY, {}), (LATER, {}), (RULES, more)):
            journal, _ = self.booked(read(path))
            self.assertGreater(len(counted(journal)), 5, path.name)
            self.assertEqual(disagreed(journal), found, path.name)

    def test_what_nobody_counted_is_said(self):
        self.booked(read(STORY))
        statement = json.loads(needs(self, "close", self.folder / "journal.ndjson", self.folder / "policy.json"))
        self.assertEqual(sorted((doubt["unit"], doubt["amount"], doubt["place"]) for doubt in statement["doubts"] if doubt["kind"] == "uncounted"),
                         [("item:steel", "1", "foundry"), ("item:water", "6", "borealis")])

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
        self.assertNotIn("max_fuel", json.dumps(convert(tables, "lantern")))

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
        })

    def test_a_first_look_that_saw_something_else_does_not_vouch_for_the_opening(self):
        tables = read(LATER)
        first = next(row for row in tables["sights"] if row["event_id"] == "postgres:48")
        first["credits_centi"] = str(int(first["credits_centi"]) + 1)
        found = self.opened(tables)
        self.assertIn("wallet:pilot-1", found["opening/open"][1])
        self.assertEqual(found["opening/open/postgres:48"], (["postgres:48"], ["tank:pilot-1"]))
        self.assertEqual(disagreed(self.booked(tables)[0]), {("postgres:48/count", "cr", "wallet:pilot-1"): 1, ("postgres:79/count", "cr", "wallet:pilot-1"): -1})

    def test_a_store_read_in_the_first_hour_opens_the_books_and_a_later_one_does_not(self):
        for wait, opened, wrong in ((0, {"water": "12"}, {}), (2 * HOUR, {}, {("postgres:2/count", "item:water", "aurora"): 12})):
            world = World(["pilot-1"], 5000)
            world.at += wait
            world.inspect("pilot-1", {"water": "12"})
            journal, _ = self.booked(world.tables())
            opens = [one for event in self.events(world.tables(), "open").values() for one in event["data"].get("goods", [])]
            self.assertEqual({one["item"]: one["units"] for one in opens}, opened)
            self.assertEqual(disagreed(journal), wrong)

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
        text = self.part("**The same account after another command**", "**What the receipts are worth**")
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

    def test_the_two_books_differ_by_the_amounts_on_the_page(self):
        def centi(text):
            return int(text.replace(",", "").replace(".", "").replace("\u2212", "-"))
        text = self.part("## One story, two books", "## The mapping in short")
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
        self.assertEqual(said, set(convert(read(STORY), "lantern")[2]) - {"format"})

    def test_every_link_leads_somewhere(self):
        def heads(text):
            return {re.sub(r"[^\w\- ]", "", line.lstrip("#").strip().lower()).replace(" ", "-") for line in text.splitlines() if line.startswith("#")}
        for link in re.findall(r"\]\(([^)]+)\)", self.TEXT):
            path, _, head = link.partition("#")
            target = (ROOT / "docs" / path) if path else ROOT / "docs/ecdysis.md"
            self.assertTrue(target.exists(), link)
            self.assertTrue(not head or head in heads(target.read_text()), link)


class Mistakes(unittest.TestCase):
    def refused(self, change, reason):
        tables = copy.deepcopy(read(STORY))
        change(tables)
        with self.assertRaisesRegex(Refused, reason):
            convert(tables, "lantern")

    def test_a_file_that_is_cut_short(self):
        lines = STORY.read_text().splitlines()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "rows.ndjson"
            for keep, reason in ((lines[:-1], "no end line"), (lines[1:], "does not start"), (lines[:300] + lines[301:], "the end line says"),
                                 ([lines[0].replace("ecdysis/1", "ecdysis/2"), *lines[1:]], "unknown export version"),
                                 (["{", *lines], "line 1"), (['{"table":"export"}', *lines], "line 1: a line holds")):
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

    def test_a_correction_that_nobody_dated(self):
        def change(tables):
            tables["fact_interpretations"].clear()
        self.refused(change, "nobody says when it was read again")

    def test_a_window_no_epoch_covers(self):
        def change(tables):
            tables["game_epochs"].clear()
        self.refused(change, "no epoch covers")

    def test_a_name_that_must_stay_private(self):
        def change(tables):
            for row in tables["events"]:
                row["base_id"] = row["base_id"] and "Aurora Station"
        self.refused(change, "is no public name")


class World:
    def __init__(self, pilots, cash=None):
        self.at, self.seq, self.pilots = START, 0, pilots
        self.postings, self.events, self.facts, self.reread, self.stores = [], [], [], [], []
        self.held, self.sums, self.sights, self.treasury_seen = Counter(), Counter(), {}, None
        for pilot in pilots if cash is not None else ():
            self.fact(pilot, "command", {}, [(f"asset:pilot_wallet:{pilot}", "equity:opening_balance", "cr", cash, "starter_capital")])

    def step(self):
        return 1000, 0

    def fact(self, pilot, kind, payload, moves, seen=True):
        self.seq += 1
        wait, delay = self.step()
        self.at += wait
        id = f"postgres:{self.seq}"
        self.facts.append({"seq": str(self.seq), "received_at_ms": str(self.at + delay)})
        self.events.append({"event_id": id, "at_ms": str(self.at), "epoch_id": "epoch:1", "source": "holder_journal", "kind": kind, "order_id": None,
                            "order_revision_id": None, "procedure_key": None, "pilot_id": pilot, "base_id": "aurora", "system_id": "system-1",
                            "poi_id": None, "payload_json": payload})
        self.post(id, id, self.at, pilot, moves)
        if seen:
            self.sights[pilot] = [*self.sights.get(pilot, [])[:1], self.sight(id, pilot)]
        return id

    def sight(self, id, pilot):
        return {"pilot_id": pilot, "event_id": id, "at_ms": str(self.at), "credits_centi": str(self.cash(pilot)),
                "fuel": str(self.held["item:fuel", f"tank:{pilot}"]), "cargo_json": self.inside(f"hold:{pilot}")}

    def inside(self, place):
        return {unit[5:]: str(amount) for unit, amount in self.stock(place)}

    def stock(self, place):
        return sorted((unit, amount) for (unit, where), amount in self.held.items() if where == place and amount > 0)

    def inspect(self, pilot, holds=None, custody="lockbox", owner="faction"):
        id = self.fact(pilot, "command", self.command("spacemolt_storage", "view_faction_storage"), [])
        self.stores = [{"epoch_id": "epoch:1", "base_id": "aurora", "custody": custody, "owner_id": owner, "observed_at_ms": str(self.at),
                        "source_fact_id": id, "continuity": "continuous", "quantities_json": self.inside("aurora") if holds is None else holds}]
        return id

    def post(self, group, event, at, pilot, moves, corrects=None, root=None):
        lines = Counter()
        for sink, source, unit, amount, basis in moves:
            for account, delta in ((sink, amount), (source, -amount)):
                self.postings.append({"posting_id": f"{group}/{unit}/{lines[unit]}", "group_id": group, "at_ms": str(at), "epoch_id": "epoch:1", "unit": unit,
                                      "line_no": str(lines[unit]), "account_id": account, "delta_scaled": str(delta), "order_id": None,
                                      "order_revision_id": None, "base_id": "aurora", "pilot_id": pilot, "procedure_key": None, "basis": basis,
                                      "event_id": event, "interpretation_version": "2" if corrects else "1", "correction_of_group_id": corrects,
                                      "suspense_root_id": root})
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

    def command(self, tool, action, **details):
        return {"tool": tool, "action": action, "outcome": "ok", "details": details, "events": []}

    def cash(self, pilot):
        return self.held["cr", f"wallet:{pilot}"]

    def insure(self, pilot, premium, **details):
        self.fact(pilot, "command", self.command("spacemolt_salvage", "insure", **details), [
            ("expense:insurance_premium", f"asset:pilot_wallet:{pilot}", "cr", premium, "cash_realized")])

    def lose(self, pilot, change, died=None):
        ends = [f"asset:pilot_wallet:{pilot}", "revenue:insurance_payout"] if change > 0 else ["expense:casualty_or_disposal", f"asset:pilot_wallet:{pilot}"]
        payload = {} if died is None else {"events": [{"name": "player_died", "detail": died}]}
        self.fact(pilot, "ship_lost", payload, [(*ends, "cr", abs(change), "casualty_writeoff")])

    def give(self, pilot, other, amount):
        self.fact(pilot, "command", self.command("spacemolt_storage", "deposit", target_id=other), [
            ("asset:transfer_control_out:fleet", f"asset:pilot_wallet:{pilot}", "cr", amount, "internal_transfer")])

    def receive(self, pilot, other, amount, seen=True):
        self.fact(other, "gift_received", {"signal": "gift_received", "events": [{"name": "gift_received", "detail": {"senderId": pilot}}]}, [
            (f"asset:pilot_wallet:{other}", "asset:transfer_control_in:fleet", "cr", amount, "internal_transfer")], seen)

    def drift(self, pilot, amount):
        return self.fact(pilot, "observed", {}, [(f"asset:pilot_wallet:{pilot}", "equity:unattributed", "cr", amount, "audit_adjustment")])

    def tables(self):
        until = START + HOUR * ((self.at - START) // HOUR + 1)
        tables = {name: [] for name in COLUMNS["tables"]}
        tables["export"] = [{"format": "gaiap-ecdysis/1", "epoch": "", "from_ms": str(START), "until_ms": str(until), "snapshot_ms": str(until),
                             "last_fact_seq": str(self.seq), "booked_fact_seq": str(self.seq), "treasury_seen_ms": self.treasury_seen,
                             "oldest_posting_ms": str(START), "oldest_event_ms": str(START)}]
        tables["game_epochs"] = [{"epoch_id": "epoch:1", "started_at_ms": str(START - HOUR)}]
        tables["balances"] = [{"account_id": account, "unit": unit, "basis": "", "epoch_key": "epoch:1", "before_scaled": "0", "within_scaled": str(amount),
                               "after_scaled": "0", "within_count": "1"} for (unit, account), amount in self.sums.items()]
        tables.update(postings=self.postings, events=self.events, game_facts=self.facts, fact_interpretations=self.reread,
                      storage_observation_latest=self.stores, sights=[one for pilot in sorted(self.sights) for one in self.sights[pilot]],
                      pilot_checkpoints=[{"pilot_id": pilot, "name": pilot} for pilot in self.pilots])
        return tables


class Random(World):
    def __init__(self, seed):
        self.dice = random.Random(seed)
        super().__init__([f"pilot-{number}" for number in range(1, self.dice.randint(2, 5))])
        self.gaps, self.results, self.spent, self.found, self.away = [], Counter(), 0, 0, []
        for pilot in self.pilots:
            self.fact(pilot, "command", {}, [
                (f"asset:pilot_wallet:{pilot}", "equity:opening_balance", "cr", self.dice.randint(50_000, 90_000), "starter_capital"),
                (f"stock:ship_tank:{pilot}:fuel", "equity:opening_balance:fuel", "item:fuel", self.dice.randint(20, 90), "starter_capital")])
        acts = (self.buy, self.sell, self.refuel, self.travel, self.mine, self.deposit, self.withdraw, self.stray, self.stray, self.gift, self.gift,
                self.arrive, self.bank, self.audit, self.inspect, self.explain, self.reread_one)
        for _ in range(self.dice.randint(30, 90)):
            self.dice.choice(acts)(self.dice.choice(self.pilots))
        while self.away:
            self.arrive()

    def step(self):
        return self.dice.randint(1, 40_000), self.dice.randint(0, 5000)

    def buy(self, pilot):
        item, units, price = self.dice.choice(("water", "ore", "steel")), self.dice.randint(1, 20), self.dice.randint(1, 900)
        if self.cash(pilot) >= units * price:
            self.spent += units * price
            self.fact(pilot, "command", self.command("spacemolt", "buy", item_id=item, quantity=units), [
                ("expense:market_purchase", f"asset:pilot_wallet:{pilot}", "cr", units * price, "cash_realized"),
                (f"stock:pilot_cargo:{pilot}:{item}", f"revenue:purchase_volume:{item}", f"item:{item}", units, "cash_realized")])

    def sell(self, pilot):
        if stock := self.stock(f"hold:{pilot}"):
            unit, has = self.dice.choice(stock)
            units, price = self.dice.randint(1, has), self.dice.randint(1, 900)
            total, item = units * price, unit[5:]
            fee = self.dice.choice((0, total // 100))
            self.results["revenue:goods"] -= total
            self.results["expense:fee"] += fee
            moves = [(f"asset:pilot_wallet:{pilot}", "revenue:market_sale", "cr", total - fee, "cash_realized")]
            if fee:
                moves.append(("expense:exchange_or_service_fee", "revenue:market_sale", "cr", fee, "cash_realized"))
            moves.append((f"expense:cogs_volume:{item}", f"stock:pilot_cargo:{pilot}:{item}", unit, units, "cash_realized"))
            self.fact(pilot, "command", self.command("spacemolt", "sell", item_id=item, quantity_sold=units), moves)

    def refuel(self, pilot):
        units, price = self.dice.randint(1, 30), self.dice.randint(1, 300)
        if self.cash(pilot) >= units * price:
            self.spent += units * price
            self.fact(pilot, "command", self.command("spacemolt", "refuel", fuel=units), [
                ("expense:fuel_purchase", f"asset:pilot_wallet:{pilot}", "cr", units * price, "cash_realized"),
                (f"stock:ship_tank:{pilot}:fuel", "revenue:purchase_volume:fuel", "item:fuel", units, "cash_realized")])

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
            self.gaps.append((self.drift(pilot, amount), pilot, amount, self.at))
        elif self.cash(pilot) >= amount:
            self.found -= amount
            self.fact(pilot, "observed", {}, [("equity:unattributed", f"asset:pilot_wallet:{pilot}", "cr", amount, "audit_adjustment")])

    def solved(self):
        gap = self.gaps.pop(self.dice.randrange(len(self.gaps)))
        self.found -= gap[2]
        self.results["revenue:service"] -= gap[2]
        return gap, [("equity:unattributed", "revenue:mission_or_bounty", "cr", gap[2], "cash_realized")]

    def explain(self, _):
        if self.gaps:
            (source, pilot, _, _), moves = self.solved()
            id = self.fact(pilot, "command", self.command("spacemolt", "complete_mission"), [])
            self.post(f"{id}|suspense:{source}:1", id, self.at, pilot, moves, root=f"{source}:1")

    def reread_one(self, _):
        if self.gaps:
            (source, pilot, _, at), moves = self.solved()
            self.post(f"{source}|v2", source, at, pilot, moves, corrects=source)
            self.reread.append({"source_group_id": source, "updated_at_ms": str(self.at + 6000 + len(self.reread))})

    def gift(self, pilot):
        other = self.dice.choice([one for one in self.pilots if one != pilot] or [None])
        amount = self.dice.randint(1, 5000)
        if other and self.cash(pilot) >= amount:
            self.give(pilot, other, amount)
            self.away.append((pilot, other, amount))

    def arrive(self, _=None):
        if self.away:
            self.receive(*self.away.pop(self.dice.randrange(len(self.away))), seen=self.dice.random() < 0.5)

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
            ("asset:transfer_control_in:treasury", unread, "internal_transfer"), ("revenue:faction_treasury_unattributed", extra, "audit_adjustment")) if amount]
        self.fact(pilot, "command", self.command("spacemolt_faction", "info"), moves)
        self.treasury_seen = str(self.at)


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
