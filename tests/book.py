"""Book events and compare the journal with hand-worked balances, random replays and planted mistakes."""

import gzip
import json
import random
import re
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from itertools import permutations, product
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
CHART = (ROOT / "crates/ledger/src/chart.rt").read_text()
TAKES = dict(re.findall(r'(?:row|contra)\("([^"]+)".*, "([a-z]*)"\)', CHART))
TAKES.update({code: "pilqaw" for code in re.findall(r'once\("([^"]+)"', CHART)})
DIMS = {"p": "place", "i": "item", "l": "lot", "q": "purpose", "a": "actor", "w": "party"}
HEARD, MADE = set(), defaultdict(set)
GUARDS = {"The books hold less than this takes", "Unhandled kind of event", "{} still carries cost", "One side comes to {left}, the other to {right}"}
SCHEMA = json.loads((ROOT / "schema/event-v1.schema.json").read_text())
SHAPE = Draft202012Validator(SCHEMA)
WORDS = (ROOT / "crates/book/src/words.rt").read_text()
KINDS = re.findall(r'^    kind\("([a-z]+)"', WORDS, re.M)
STANDARD = (ROOT / "STANDARD.md").read_text()
CASH = {"as": "cash", "place": "treasury"}
WEEK = 7 * 24 * 3600 * 1000
POLICY = {"format": "gaiap-policy/1", "entity": "lantern", "period": {"fromMs": "0", "toMs": "1000", "knownByMs": "2000"},
          "prior": None, "pools": "place", "materiality": "0", "purposes": [], "places": [], "parties": [], "uses": [],
          "quotes": [], "baseline": None, "public": None}


def event(identity, kind, time, data, at=None, seen=None, known=None, evidence=True, revision=1, corrects=None):
    seen = time if seen is None else seen
    known = seen if known is None else known
    proof = [f"receipt-{identity}"] if evidence is True else list(evidence or [])
    clock = lambda moment: None if moment is None else str(moment)
    return {"format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": identity, "kind": kind,
            "effectiveMs": clock(time), "observedMs": clock(seen), "admittedMs": clock(known), "revision": revision,
            "corrects": corrects, "evidence": proof, "at": at or {}, "data": data}


def behind(*names):
    return [name for one in names for name in (one, f"receipt-{one}")]


def goods(item, units, amount=False, **rest):
    line = {"item": item, "units": None if units is None else str(units)}
    if amount is not False:
        line["amount"] = None if amount is None else str(amount)
    return {**line, **rest}


def quote(item, price, depth=1000, at=1, side="bid", place="aurora"):
    return {"item": item, "place": place, "side": side, "price": str(price), "depth": None if depth is None else str(depth), "atMs": str(at)}


def lines(rows):
    return "".join(json.dumps(row) + "\n" for row in rows)


def code(end):
    return ":".join(end["account"].split(":")[:2])


def cell(entry, end):
    dims = {**entry["at"], **{key: value for key, value in end.items() if key != "account"}}
    return " ".join([end["account"]] + [dims[DIMS[mark]] for mark in "pilqaw" if mark in TAKES[code(end)] and dims.get(DIMS[mark])])


def balances(entries, units=None):
    total = defaultdict(int)
    for entry in dated(entries):
        for move in entry["moves"]:
            amount = int(move["amount"])
            total[f"{move['unit']} {cell(entry, move['from'])}"] -= amount
            total[f"{move['unit']} {cell(entry, move['to'])}"] += amount
    return {key: value for key, value in total.items() if value and (units is None or key.split(" ")[0] in units)}


def dated(entries):
    return [entry for entry in entries if entry["effectiveMs"] is not None]


def hollow(cells):
    units, blank, wrong = defaultdict(int), defaultdict(int), []
    for key, amount in cells.items():
        (kind, _, item), where = key.split(" ")[0].partition(":"), key.partition(" ")[2]
        if where.startswith("held:") and kind in ("item", "unpriced"):
            (units if kind == "item" else blank)[item] += amount
            if kind == "unpriced" and where.startswith("held:service") and not 0 <= amount <= cells.get(f"item:{item} {where}", 0):
                wrong.append(key)
    return wrong + [item for item, amount in blank.items() if not 0 <= amount <= units[item]]


def open_items(entries):
    size, used, side = {}, defaultdict(int), {}
    for entry in dated(entries):
        for index, move in enumerate(entry["moves"]):
            ends = [move["from"]["account"], move["to"]["account"]]
            if "equity:unidentified" not in ends:
                continue
            if move["clears"]:
                used[move["clears"]] += int(move["amount"])
            else:
                size[f"{entry['id']}:{index}"] = int(move["amount"])
                side[f"{entry['id']}:{index}"] = "missing" if ends[1] == "equity:unidentified" else "found"
    return {key: (side[key], size[key] - used[key]) for key in size if size[key] > used[key]}


class Case(unittest.TestCase):
    maxDiff, shaped = None, True

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def run_book(self, rows, prior=None, seconds=None, **policy):
        (self.folder / "events.ndjson").write_text(rows if isinstance(rows, str) else lines(rows))
        (self.folder / "policy.json").write_text(json.dumps({**POLICY, **policy}))
        flags = []
        if prior is not None:
            (self.folder / "prior.ndjson").write_text(prior)
            flags = ["--prior", self.folder / "prior.ndjson"]
        return subprocess.run([BINARY, "book", *flags, self.folder / "events.ndjson", self.folder / "policy.json"],
                              text=True, capture_output=True, timeout=seconds)

    def raw(self, rows, prior=None, **policy):
        result = self.run_book(rows, prior, **policy)
        self.assertEqual(result.returncode, 0, result.stderr)
        for row in rows if self.shaped else []:
            SHAPE.validate(row)
        for entry in map(json.loads, result.stdout.splitlines() if self.shaped else []):
            MADE[entry["kind"] if entry["revision"] == 1 else "corrected"] |= {(code(move["from"]), code(move["to"])) for move in entry["moves"]}
        return result.stdout

    def book(self, rows, **policy):
        text = self.raw(rows, **policy)
        (self.folder / "journal.ndjson").write_text(text)
        again = subprocess.run([BINARY, "journal", self.folder / "journal.ndjson"], text=True, capture_output=True)
        self.assertEqual((again.returncode, again.stdout), (0, text), again.stderr)
        return [json.loads(row) for row in text.splitlines()]

    def refuse(self, rows, *words, **policy):
        self.refused(self.run_book(rows, **policy), *words)

    def refused(self, result, *words):
        self.assertEqual((result.returncode, result.stdout), (1, ""), result)
        HEARD.add(result.stderr)
        for word in words:
            self.assertIn(word, result.stderr)

    def with_limits(self):
        if "limits" in self.run_book([START], limits={"idleMs": None}).stderr:
            self.skipTest("this policy has no limits yet")

    def idle(self, days):
        return {"idleMs": days and str(days * WEEK // 7), "reason": "The way to Borealis is long"}

    def expect(self, entries, wanted, *units):
        chosen = units or {key.split(" ")[0] for key in wanted}
        self.assertEqual(balances(entries, chosen), wanted)


START = event("start", "open", 0, {"balances": [{**CASH, "amount": "100000"}]})


class Kinds(Case):
    def test_open_states_every_position(self):
        entries = self.book([
            event("a", "begin", 0, {"as": "job"}, {"lot": "job-0", "place": "foundry", "purpose": "plates"}),
            event("b", "open", 0, {
                "balances": [{**CASH, "amount": "1000"}, {"as": "receivable", "lot": "old-1", "party": "vega", "amount": "300", "dueMs": "50"},
                             {"as": "borrowed", "lot": "loan-1", "party": "bank", "amount": "400"}],
                "goods": [goods("ore", 10, 100, place="quarry"), goods("gas", 7, None, place="quarry")],
                "plant": [{"lot": "mill-1", "item": "mill", "place": "foundry", "amount": "900", "wear": "100", "residual": "100",
                           "life": {"in": "cycles", "units": "8"}}],
                "into": [{"to": "job-0", "amount": "50"}]}),
        ])
        self.expect(entries, {
            "cr asset:cash treasury": 1000, "cr asset:receivable old-1 vega": 300, "cr liability:borrowed loan-1 bank": -400,
            "cr asset:stock quarry ore": 100, "cr asset:plant foundry mill mill-1": 900, "cr asset:wear foundry mill mill-1": -100,
            "cr asset:wip foundry job-0": 50, "cr equity:opening": -1850, "cr memo:life:end mill-1": 100, "cr memo:contra mill-1": -100})
        self.expect(entries, {
            "item:ore held:free quarry": 10, "item:ore in:opening quarry": -10, "item:gas held:free quarry": 7,
            "item:gas in:opening quarry": -7, "unpriced:gas held:free quarry": 7, "unpriced:gas in:opening quarry": -7,
            "item:mill held:service foundry mill-1": 1, "item:mill in:opening foundry": -1, "life:cycles memo:life mill-1": 8,
            "life:cycles memo:contra mill-1": -8, "clock memo:due old-1 vega": 50, "clock memo:contra old-1": -50,
            "count memo:open:job foundry job-0 plates": 1, "count memo:contra job-0": -1})

    def test_buy_lands_charges_in_the_cost(self):
        data = {"goods": [goods("ore", 10, 600), goods("gas", 5, 300)],
                "charges": [{"as": "fee", "amount": "30"}, {"as": "freight", "amount": "60"}],
                "by": [{**CASH, "amount": "400"}, {"as": "payable", "lot": "bill-1", "amount": "500", "dueMs": "900"},
                       {"as": "payable:retained", "lot": "bill-1", "amount": "90"}]}
        entries = self.book([START, event("b", "buy", 10, data, {"place": "aurora", "party": "vega"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99600, "cr liability:payable bill-1 vega": -500,
            "cr liability:payable:retained bill-1 vega": -90, "cr asset:stock aurora ore": 660, "cr asset:stock aurora gas": 330})
        self.expect(entries, {"item:ore held:free aurora": 10, "item:ore in:bought aurora vega": -10,
                              "item:gas held:free aurora": 5, "item:gas in:bought aurora vega": -5})

    def test_charges_on_goods_without_a_price_are_shared_like_a_price(self):
        fees = [{"as": "fee", "amount": "30"}, {"as": "freight", "amount": "60"}]

        def costs(lines, *quotes, **rest):
            entries = self.book([START, event("b", "buy", 10, {"goods": lines, "charges": fees, "by": [CASH], **rest}, {"place": "aurora"})], quotes=list(quotes))
            return [balances(entries).get(f"cr asset:{name}", 0) for name in ("stock aurora ore", "stock aurora gas", "plant aurora hauler ship-1")]
        half = [goods("ore", 10, None), goods("gas", 5, 300)]
        self.assertEqual(costs([goods("ore", 10, 600), goods("gas", 5, 900)]), [600 + 36, 900 + 54, 0])
        self.assertEqual(costs(half), [60, 330, 0])
        self.assertEqual(costs(half, quote("gas", 60, side="ask")), [0, 390, 0])
        self.assertEqual(costs(half, quote("gas", 60)), [60, 330, 0])
        self.assertEqual(costs([goods("ore", 10, 0), goods("gas", 5, 0)]), [60, 30, 0])
        self.assertEqual(costs([goods("ore", 10, 0), goods("gas", 5, 300)]), [60, 330, 0])
        self.assertEqual(costs([goods("ore", 10, None)], plant=[{"lot": "ship-1", "item": "hauler", "amount": "50"}]), [40, 0, 100])

    def test_what_came_for_a_price_of_zero_is_unpriced(self):
        at, vega = {"place": "aurora"}, {"place": "aurora", "party": "vega"}
        water = lambda name, kind, time, units, amount, party="kestrel": event(name, kind, time, {"goods": [goods("water", units, amount)], "by": [CASH]}, {**at, "party": party})
        shop = lambda amount, party="guests": self.book([START, water("g", "buy", 1, 10, amount, "vega"), water("b", "buy", 2, 10, 8000), water("s", "sell", 3, 10, 10000, party)])
        self.assertEqual(shop(0), shop(None))
        left = balances(shop(0))
        self.assertEqual([left[f"cr {name} aurora water{party}"] for name, party in (("asset:stock", ""), ("expense:goods", " guests"))], [10 * 8000 // 20] * 2)
        self.assertEqual([left[f"unpriced:water {name}"] for name in ("held:free aurora", "out:sold aurora guests")], [10 * 10 // 20] * 2)
        left = balances(shop(0, "kestrel"))
        self.assertEqual([left.get(f"{unit} aurora{more}", 0) for unit, more in (("cr asset:stock", " water"), ("cr revenue:gain", " water kestrel"), ("unpriced:water held:free", ""), ("item:water held:free", ""))], [0, 8000 - 10000, 10, 10])

        def held(*rows, unit):
            found = balances(self.book([START, *rows]))
            return found.get(f"{unit} held:free aurora", 0), found.get(f"unpriced:{unit[5:]} held:free aurora", 0), found.get(f"cr asset:stock aurora {unit[5:]}", 0)

        opened = event("o", "open", 0, {"goods": [goods("water", 10, 5000)]}, at)
        self.assertEqual(held(event("o", "open", 0, {"goods": [goods("water", 10, 0)]}, at), unit="item:water"), (10, 0, 0))
        self.assertEqual(held(event("g", "gain", 1, {"how": "contributed", "goods": [goods("water", 10, 0)]}, {**at, "party": "pilot-5"}), unit="item:water"), (10, 10, 0))
        self.assertEqual(held(opened, water("s", "sell", 1, 10, 8000, "vega"), water("b", "buy", 2, 15, 0, "vega"), unit="item:water"), (15, 5, 5000))
        cash = {**CASH, "amount": "5000"}
        self.assertEqual(held(event("b", "buy", 1, {"goods": [goods("water", 10)], "by": [cash], "back": [cash]}, vega), unit="item:water"), (10, 10, 0))
        cent = event("b", "buy", 1, {"goods": [goods("water", 5), goods("tea", 5)], "total": "1", "by": [CASH]}, vega)
        self.assertEqual([held(cent, unit="item:water"), held(cent, unit="item:tea")], [(5, 0, 1), (5, 5, 0)])
        ship = {"lot": "ship-1", "item": "hauler"}
        free = event("f", "buy", 1, {"plant": [{**ship, "amount": "0"}]}, vega)
        swap = event("x", "buy", 3, {"give": [{"lot": "ship-1"}], "goods": [goods("plate", 8)]}, vega)
        self.assertEqual(balances(self.book([START, free]))["unpriced:hauler held:service aurora ship-1"], 1)
        self.assertEqual(held(free, swap, unit="item:plate"), (8, 8, 0))
        written = [event("f", "buy", 1, {"plant": [{**ship, "amount": "900"}], "by": [CASH]}, vega), event("w", "impair", 2, {"plant": [{"lot": "ship-1", "amount": "900"}]})]
        self.assertEqual(held(*written, swap, unit="item:plate"), (8, 0, 0))

    def test_who_counts_or_writes_down_did_not_do_it(self):
        crates, who = {"goods": [goods("crate", 10, 8000)]}, {"actor": "pilot-1"}
        looks = [("count", {"goods": [goods("crate", 5)], "cash": [{"place": "treasury", "amount": "99000"}]}), ("gap", {"how": "missing", "goods": [goods("crate", 5)]}), ("impair", {"cause": "price", "goods": [goods("crate", 10, 4000)]})]
        for kind, data in looks:
            with self.subTest(kind):
                books = [self.book([START, event("own", "open", 0, crates, {"place": "aurora"}), event("e", kind, 5, told, {"place": "aurora", **at})])
                         for told, at in ((data, {}), (data, who), ({**data, "goods": [{**line, **who} for line in data["goods"]]}, {}))]
                self.assertEqual(books, books[:1] * 3)
                self.assertNotIn("actor", json.dumps(books))
        left = balances(self.book([START, event("own", "open", 0, crates, {"place": "aurora"}), event("c", "count", 5, looks[0][1], {"place": "aurora", **who})]), {"cr"})
        self.assertEqual(left["cr equity:unidentified aurora crate"], 5 * 800)
        used = self.book([START, event("own", "open", 0, crates, {"place": "aurora"}), event("u", "use", 5, {"goods": [goods("crate", 5)], "into": [{"as": "supplies"}]}, {"place": "aurora", **who})])
        self.assertEqual(used[-1]["at"]["actor"], "pilot-1")

    def test_who_gives_something_up_did_not_lose_it(self):
        who, hole = {"actor": "pilot-1"}, event("m", "gap", 2, {"how": "missing", "goods": [goods("crate", 5)], "cash": [{"place": "treasury", "amount": "90"}]}, {"place": "aurora"})
        start = [START, event("own", "open", 0, {"goods": [goods("crate", 10, 8000)]}, {"place": "aurora"}), hole]
        crates, gap = [goods("crate", 5, of="m")], [{"as": "gap", "of": "m", "place": "treasury", "amount": "90"}]
        ways = [("lose", {"cause": "shrinkage", "goods": crates}), ("spend", {"by": gap, "into": [{"as": "shrinkage"}]}), ("lose", {"cause": "shrinkage", "goods": [goods("crate", 2)]})]
        for kind, data in ways:
            with self.subTest(kind, data=data):
                books = [self.book([*start, event("e", kind, 9, data, {"place": "aurora", **at})]) for at in ({}, who)]
                self.assertEqual(*books)
                self.assertIn("expense:shrinkage", [move["to"]["account"] for move in books[0][-1]["moves"]])
                self.assertNotIn("actor", json.dumps(books[0]))
        cost = lambda *into: balances(self.book([*start, event("e", "spend", 2, {"by": gap, "into": [{"as": word, "amount": amount, **more} for word, amount, more in into]}, who)]), {"cr"})
        both = cost(("shrinkage", "40", {}), ("fee", "50", {}))
        self.assertEqual((both["cr expense:shrinkage"], both["cr expense:fee pilot-1"]), (40, 50))
        both = cost(("shrinkage", "40", {"actor": "pilot-2"}), ("fee", "50", {"actor": "pilot-2"}))
        self.assertEqual((both["cr expense:shrinkage"], both["cr expense:fee pilot-2"]), (40, 50))
        raided = self.book([*start, event("e", "lose", 2, {"cause": "raid", "goods": crates}, {"place": "aurora", **who})])
        self.assertEqual(balances(raided, {"cr"})["cr expense:loss:raid aurora crate pilot-1"], 4000)

    def test_buy_a_bundle_for_one_price(self):
        entries = self.book([START, event("b", "buy", 10, {"goods": [goods("ore", 1), goods("gas", 1)], "total": "101", "by": [CASH]}, {"place": "aurora"})])
        self.assertEqual(balances(entries)["cr asset:stock aurora ore"], 51)
        self.assertEqual(balances(entries)["cr asset:stock aurora gas"], 50)

    def test_buy_from_a_prepayment(self):
        entries = self.book([
            START,
            event("a", "pay", 5, {"from": [CASH], "to": [{"as": "advance", "lot": "po-1", "party": "vega", "amount": "700"}]}),
            event("b", "buy", 10, {"goods": [goods("ore", 10, 1000)], "by": [{"as": "advance", "lot": "po-1", "amount": "700"},
                                                                           {"as": "payable", "lot": "po-1"}]},
                  {"place": "aurora", "party": "vega"})])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99300, "cr asset:stock aurora ore": 1000,
                              "cr liability:payable po-1 vega": -300})

    def test_gain_has_a_cost_only_when_an_owner_can_show_it(self):
        entries = self.book([
            event("a", "gain", 1, {"how": "mined", "goods": [goods("ore", 10, None)]}, {"place": "quarry", "actor": "pilot-1"}),
            event("b", "gain", 2, {"how": "given", "goods": [goods("ore", 5, None)]}, {"place": "quarry", "party": "vega"}),
            event("c", "gain", 3, {"how": "contributed", "goods": [goods("ore", 5, 40)]}, {"place": "quarry", "party": "pilot-2"}),
            event("d", "gain", 4, {"how": "looted", "goods": [goods("scrap", 3, None)]}, {"place": "aurora", "party": "raider"})])
        self.expect(entries, {"cr asset:stock quarry ore": 40, "cr equity:contributed pilot-2": -40})
        self.expect(entries, {
            "item:ore held:free quarry": 20, "item:ore in:mined quarry pilot-1": -10, "item:ore in:given quarry vega": -5,
            "item:ore in:given quarry pilot-2": -5, "unpriced:ore held:free quarry": 15, "unpriced:ore in:mined quarry pilot-1": -10,
            "unpriced:ore in:given quarry vega": -5,
            "item:scrap held:free aurora": 3, "item:scrap in:looted aurora raider": -3, "unpriced:scrap held:free aurora": 3,
            "unpriced:scrap in:looted aurora raider": -3})

    def test_sell_reproduces_the_published_entry(self):
        entries = self.book([
            START,
            event("b", "buy", 100, {"goods": [goods("water", 10, 10000)], "by": [CASH]}, {"place": "aurora"}),
            event("e42", "sell", 900, {"goods": [goods("water", 4, 6000)], "charges": [{"as": "fee", "amount": "200"}], "by": [CASH]},
                  {"place": "aurora", "purpose": "guest-water", "actor": "pilot-3", "party": "vega"}, 901, 905, ["fill-42"])])
        page = (ROOT / "docs/formats.md").read_text()
        published = json.loads(re.search(r"```json\n(\{\"format\":\"gaiap-ledger/2\".*?)\n```", page, re.S)[1])
        self.assertEqual(entries[-1], published)

    def test_sell_a_bundle_on_credit(self):
        entries = self.book([
            START,
            event("b", "buy", 1, {"goods": [goods("water", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
            event("s", "sell", 2, {"goods": [goods("water", 2)],
                                   "services": [{"as": "berth", "weight": "400"}, {"as": "unearned", "lot": "stay-1", "weight": "200"}],
                                   "total": "802", "by": [{"as": "receivable", "lot": "inv-1", "dueMs": "99"}]},
                  {"place": "aurora", "party": "guest-1"}),
            event("e", "earn", 3, {"services": [{"as": "berth"}], "by": [{"as": "unearned", "lot": "stay-1", "amount": "200"}]},
                  {"place": "aurora", "party": "guest-1"}),
            event("c", "collect", 4, {"from": [{"as": "receivable", "lot": "inv-1"}], "to": [{**CASH, "amount": "802"}]}, {"party": "guest-1"})], quotes=[quote("water", 100)])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99802, "cr asset:stock aurora water": 800,
            "cr expense:goods aurora water guest-1": 200, "cr revenue:goods aurora water guest-1": -201,
            "cr revenue:service:berth aurora guest-1": -(401 + 200)})
        self.expect(entries, {}, "clock")

    def test_move_keeps_cost_and_makes_no_profit(self):
        entries = self.book([
            START,
            event("b", "buy", 1, {"goods": [goods("ore", 3, 100)], "by": [CASH]}, {"place": "quarry"}),
            event("m", "move", 2, {"goods": [goods("ore", 2)], "from": {"place": "quarry"}, "to": {"place": "foundry"}}),
            event("c", "move", 3, {"cash": [{"amount": "500"}], "from": {"place": "treasury"}, "to": {"place": "aurora"}})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99400, "cr asset:cash aurora": 500,
            "cr asset:stock quarry ore": 33, "cr asset:stock foundry ore": 67})
        self.expect(entries, {"item:ore held:free quarry": 1, "item:ore held:free foundry": 2, "item:ore in:bought quarry": -3})

    def test_resting_orders_fill_in_part_and_return_the_rest(self):
        entries = self.book([
            START,
            event("s", "gain", 0, {"how": "contributed", "goods": [goods("plate", 10, 1000)]}, {"place": "aurora"}),
            event("bid", "begin", 1, {"as": "bid", "cash": [{"place": "treasury", "amount": "1000"}], "committed": "1000"},
                  {"lot": "bid-7", "place": "aurora", "purpose": "fuel"}),
            event("fill", "buy", 2, {"goods": [goods("fuel", 4, 380)], "by": [{"as": "escrow", "amount": "400"}],
                                     "back": [{**CASH, "amount": "20"}]}, {"lot": "bid-7", "party": "vega"}),
            event("ask", "begin", 3, {"as": "ask", "goods": [goods("plate", 6)], "from": {"place": "aurora"}},
                  {"lot": "ask-1", "place": "aurora"}),
            event("sold", "sell", 4, {"goods": [goods("plate", 2, 300)], "from": {"lot": "ask-1"}, "by": [CASH]},
                  {"lot": "ask-1", "party": "vega"}),
        ])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99320, "cr asset:restricted aurora bid-7": 600,
            "cr asset:stock aurora fuel": 380, "cr asset:stock aurora plate": 1000 - 200,
            "cr expense:goods aurora plate ask-1 vega": 200, "cr revenue:goods aurora plate ask-1 vega": -300,
            "cr equity:contributed": -1000, "cr memo:committed bid-7 fuel": 600, "cr memo:contra bid-7": -600})
        ended = self.book([json.loads(row) for row in lines([
            START,
            event("s", "gain", 0, {"how": "contributed", "goods": [goods("plate", 10, 1000)]}, {"place": "aurora"}),
            event("bid", "begin", 1, {"as": "bid", "cash": [{"place": "treasury", "amount": "1000"}], "committed": "1000"},
                  {"lot": "bid-7", "place": "aurora", "purpose": "fuel"}),
            event("ask", "begin", 3, {"as": "ask", "goods": [goods("plate", 6)], "from": {"place": "aurora"}},
                  {"lot": "ask-1", "place": "aurora"}),
            event("off", "close", 5, {"cash": [{"place": "treasury"}]}, {"lot": "bid-7"}),
            event("out", "close", 5, {"to": {"place": "aurora"}}, {"lot": "ask-1"})]).splitlines()])
        self.expect(ended, {"cr equity:opening": -100000, "cr asset:cash treasury": 100000, "cr asset:stock aurora plate": 1000,
                            "cr equity:contributed": -1000})
        self.expect(ended, {}, "count")

    def test_job_takes_inputs_and_shares_its_cost(self):
        entries = self.book([
            START,
            event("b", "buy", 1, {"goods": [goods("ore", 10, 1000)], "by": [CASH]}, {"place": "foundry"}),
            event("o", "begin", 2, {"as": "job", "goods": [goods("ore", 8)], "from": {"place": "foundry"}},
                  {"lot": "job-1", "place": "foundry", "purpose": "plates", "actor": "pilot-1"}),
            event("w", "spend", 3, {"by": [{"as": "payable:stipend", "lot": "pay-1", "party": "pilot-1", "amount": "200"}],
                                    "into": [{"to": "job-1", "as": "labor"}]}),
            event("y", "yield", 4, {"used": [goods("ore", 5)], "goods": [goods("plate", 4), goods("slag", 1)], "left": "2"}, {"lot": "job-1", "actor": "pilot-1"}),
            event("z", "yield", 5, {"used": [goods("ore", 2)], "goods": [goods("plate", 1)], "left": "1"}, {"lot": "job-1"}),
            event("c", "close", 6, {"to": {"place": "foundry"}, "into": [{"as": "waste", "weight": "3"}, {"as": "idle", "weight": "1"}]}, {"lot": "job-1"}),
        ], quotes=[quote("plate", 900), quote("slag", 400)])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99000, "cr liability:payable:stipend pay-1 pilot-1": -200,
            "cr asset:stock foundry ore": 300, "cr asset:stock foundry plate": 450 + 200, "cr asset:stock foundry slag": 50,
            "cr expense:waste foundry job-1 plates": 150, "cr expense:idle foundry job-1 plates": 50})
        self.expect(entries, {
            "item:ore held:free foundry": 3, "item:ore in:bought foundry": -10, "item:ore out:spent foundry job-1 plates": 2,
            "item:ore out:spent foundry job-1 plates pilot-1": 5, "item:plate held:free foundry": 5,
            "item:plate in:made foundry job-1 plates pilot-1": -4, "item:plate in:made foundry job-1 plates": -1,
            "item:slag held:free foundry": 1, "item:slag in:made foundry job-1 plates pilot-1": -1})

    def test_a_job_says_what_it_will_give_and_still_costs(self):
        job, foundry = {"lot": "job-1"}, {"place": "foundry"}
        rows = [START, event("b", "buy", 1, {"goods": [goods("ore", 30, 6000)], "by": [CASH]}, foundry),
                event("o", "begin", 2, {"as": "job", "goods": [goods("ore", 30)], "from": foundry, "makes": [goods("plate", 10), goods("scrap", 2)], "committed": "500"},
                      {**job, **foundry, "purpose": "plates"}),
                event("u", "use", 3, {"goods": [goods("ore", 30)], "from": job}, job),
                event("y", "yield", 4, {"goods": [goods("plate", 4), goods("slag", 1)], "left": "8"}, job),
                event("f", "spend", 5, {"by": [{**CASH, "amount": "200"}], "into": [{"to": "job-1", "as": "fee"}]}, job),
                event("m", "amend", 6, {"makes": [goods("plate", 5)]}, job),
                event("z", "yield", 7, {"goods": [goods("plate", 9)], "final": True}, job)]
        plate, scrap, cost = (f"{unit} {account} job-1 plates" for unit, account in (("item:plate", "memo:open:product foundry"), ("item:scrap", "memo:open:product foundry"), ("cr", "memo:committed")))
        marks = lambda rows: {key: value for key, value in balances(self.book(rows)).items() if key.split()[1] in ("memo:open:product", "memo:committed")}
        self.assertEqual([marks(rows[:count]) for count in range(3, 9)], [
            {plate: 10, scrap: 2, cost: 500}, {plate: 10, scrap: 2, cost: 500}, {plate: 6, scrap: 2, cost: 500}, {plate: 6, scrap: 2, cost: 300}, {plate: 5, cost: 300}, {}])
        changed = self.book(rows)[6]["moves"]
        self.assertEqual([(move["unit"], move["amount"], move["from"]["account"], move["to"]["account"]) for move in changed],
                         [("item:plate", "1", "memo:open:product", "memo:contra"), ("item:scrap", "2", "memo:open:product", "memo:contra")])
        self.assertEqual(marks([*rows[:4], event("c", "close", 5, {"into": [{"as": "waste"}]}, job)]), {})

    def test_a_job_names_its_recipe(self):
        job = {"lot": "job-1", "place": "foundry", "purpose": "plates"}
        plan = lambda **units: {"makes": [goods(item, count) for item, count in units.items()]}
        rows = [START, event("b", "buy", 1, {"goods": [goods("ore", 9, 900)], "by": [CASH]}, {"place": "foundry"}),
                event("o", "begin", 1, {"as": "job", "recipe": "plate-2", "goods": [goods("ore", 9)], "from": {"place": "foundry"}, **plan(plate=9)}, job),
                event("u", "use", 2, {"goods": [goods("ore", 9)], "from": {"lot": "job-1"}}, {"lot": "job-1"}),
                event("y", "yield", 3, {"goods": [goods("plate", 4)], "left": "5"}, {"lot": "job-1"}),
                event("m", "amend", 4, plan(slag=2, plate=1), {"lot": "job-1"}), event("z", "yield", 5, {"goods": [goods("plate", 1)], "final": True}, {"lot": "job-1"})]
        awaits = lambda count: {key.split()[0][5:]: value for key, value in balances(self.book(rows[:count])).items() if key.endswith("memo:open:product:plate-2 foundry job-1 plates")}
        self.assertEqual([awaits(count) for count in (3, 5, 6, 7)], [{"plate": 9}, {"plate": 5}, {"plate": 1, "slag": 2}, {}])
        self.expect(self.book(rows), {}, "count")

    def test_a_debt_shows_what_is_pledged_for_it(self):
        loan = lambda name, lot, party, time: event(name, "collect", time, {"from": [{"as": "borrowed", "lot": lot}], "to": [{**CASH, "amount": "6000"}]}, {"party": party})
        terms = lambda name, lot, time, *things: event(name, "amend", time, {"pledged": list(things)}, {"lot": lot})
        paid = lambda name, lot, party, time, amount: event(name, "pay", time, {"from": [CASH], "to": [{"as": "borrowed", "lot": lot, "amount": str(amount)}]}, {"party": party})
        rows = [START, event("s", "buy", 1, {"plant": [{"lot": name, "item": "hauler", "amount": "8000"} for name in ("ship-1", "ship-2")], "by": [CASH]}, {"place": "aurora"}),
                loan("a", "loan-1", "bank", 2), loan("b", "loan-2", "vega", 2), terms("c", "loan-1", 3, "ship-1", "ship-2"), terms("d", "loan-2", 4, "ship-1"),
                terms("e", "loan-1", 5, "ship-1"), paid("f", "loan-1", "bank", 6, 5999), paid("g", "loan-1", "bank", 7, 1), terms("h", "loan-2", 8)]
        first, second, other = "memo:exposed:pledge:loan-1 ship-1 bank", "memo:exposed:pledge:loan-2 ship-1 vega", "memo:exposed:pledge:loan-1 ship-2 bank"
        marks = lambda rows: {key[6:]: value for key, value in balances(self.book(rows), {"count"}).items() if "contra" not in key}
        self.assertEqual([marks(rows[:count]) for count in range(5, 11)], [{first: 1, other: 1}, {first: 1, other: 1, second: 1}, {first: 1, second: 1}, {first: 1, second: 1}, {second: 1}, {}])
        self.assertEqual([len(entry["moves"]) for entry in self.book(rows)[4:7]], [2, 1, 1])
        lost = event("l", "lose", 5, {"cause": "raid", "plant": [{"lot": "ship-1"}]})
        self.assertEqual([marks([*rows[:6], lost]), marks([*rows[:6], lost, paid("p", "loan-1", "bank", 6, 6000)])], [{other: 1}, {}])

    def test_two_lenders_of_one_loan_have_a_pledge_each(self):
        loan = lambda name, party: event(name, "collect", 2, {"from": [{"as": "borrowed", "lot": "loan-1"}], "to": [{**CASH, "amount": "900"}]}, {"party": party})
        terms = lambda name, party, *things: event(name, "amend", 3, {"pledged": list(things)}, {"lot": "loan-1", "party": party})
        rows = [START, event("s", "buy", 1, {"plant": [{"lot": name, "item": "hauler", "amount": "8000"} for name in ("ship-1", "ship-2")], "by": [CASH]}, {"place": "aurora"}),
                loan("a", "bank"), loan("b", "vega"), terms("c", "bank", "ship-1", "ship-2"), terms("d", "vega", "ship-1"),
                event("p", "pay", 4, {"from": [CASH], "to": [{"as": "borrowed", "lot": "loan-1", "amount": "900"}]}, {"party": "bank"})]
        self.expect(self.book(rows[:-1]), {"count memo:exposed:pledge:loan-1 ship-1 bank": 1, "count memo:exposed:pledge:loan-1 ship-2 bank": 1, "count memo:exposed:pledge:loan-1 ship-1 vega": 1,
                                           "count memo:contra ship-1": -2, "count memo:contra ship-2": -1})
        self.expect(self.book(rows), {"count memo:exposed:pledge:loan-1 ship-1 vega": 1, "count memo:contra ship-1": -1})

    def test_a_claim_shows_what_the_other_side_pledged(self):
        lent = event("a", "pay", 1, {"from": [{**CASH, "amount": "4000"}], "to": [{"as": "lent", "lot": "note-1"}]}, {"party": "vega"})
        terms = event("b", "amend", 1, {"pledged": ["vega-hauler"], "dueMs": "9"}, {"lot": "note-1"})
        back = event("c", "collect", 2, {"from": [{"as": "lent", "lot": "note-1"}], "to": [{**CASH, "amount": "4000"}]}, {"party": "vega"})
        self.expect(self.book([START, lent, terms]), {"count memo:claimed:pledge:note-1 vega-hauler vega": 1, "count memo:contra vega-hauler": -1, "clock memo:due note-1 vega": 9, "clock memo:contra note-1": -9})
        self.expect(self.book([START, lent, terms, back]), {}, "count", "clock")

    def test_a_transfer_keeps_the_price_that_one_member_paid_another(self):
        water, aurora = [goods("water", 10, 1000)], {"place": "aurora"}
        rows = [START, event("w", "move", 1, {"cash": [{"place": "treasury", "amount": "5000"}], "to": {"place": "wallet:pilot-2"}}),
                event("b", "buy", 1, {"goods": water, "by": [CASH]}, aurora), event("o", "begin", 2, {"as": "ask", "goods": [goods("water", 10)], "from": aurora}, {"lot": "ask-1", **aurora}),
                event("f", "move", 3, {"goods": [goods("water", 4)], "from": {"lot": "ask-1"}, "to": {"place": "hold:pilot-2"},
                                       "cash": [{"place": "wallet:pilot-2", "amount": "1200", "to": {"place": "wallet:pilot-1"}}]}, {"actor": "pilot-2"})]
        entries = self.book(rows)
        self.expect(entries, {"cr asset:cash treasury": 94000, "cr asset:cash wallet:pilot-2": 3800, "cr asset:cash wallet:pilot-1": 1200, "cr asset:stock aurora water": 600,
                              "cr asset:stock hold:pilot-2 water": 400, "cr equity:opening": -100000, "item:water held:reserved aurora ask-1": 6, "item:water held:free hold:pilot-2": 4,
                              "item:water in:bought aurora": -10}, "cr", "item:water")
        paid = [move for move in entries[-1]["moves"] if move["from"]["account"] == "asset:cash"]
        self.assertEqual([(move["amount"], move["from"]["place"], move["to"]["place"]) for move in paid], [("1200", "wallet:pilot-2", "wallet:pilot-1")])

    def test_a_trip_names_the_ship_that_flies_it(self):
        ship = event("z", "buy", 1, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "30000"}], "by": [CASH]}, {"place": "aurora"})
        trip = lambda name, lot, time: event(name, "begin", time, {"as": "run", "with": "ship-1"}, {"lot": lot, "place": "aurora", "purpose": "haul"})
        over = lambda name, lot, time: event(name, "close", time, {}, {"lot": lot})
        busy = lambda *rows: balances(self.book([START, ship, *rows]), {"count"}).get("count memo:open:busy aurora ship-1 haul", 0)
        rows = [trip("a", "trip-1", 1), trip("b", "trip-2", 5), over("c", "trip-1", 6), over("d", "trip-2", 7)]
        self.assertEqual([busy(*rows[:count]) for count in range(1, 5)], [1, 2, 1, 0])
        lost = event("l", "lose", 5, {"cause": "raid", "plant": [{"lot": "ship-1"}]}, {"purpose": "haul"})
        after = self.book([START, ship, rows[0], lost, rows[2]])
        self.expect(after, {}, "count")
        self.assertEqual([sum(move["from"]["account"] == "memo:open:busy" for move in entry["moves"]) for entry in after[-2:]], [1, 0])
        aurora = {"place": "aurora"}
        launched = self.book([START, event("x", "buy", 1, {"goods": [goods("drone", 1, 900)], "by": [CASH]}, aurora),
                              event("a", "begin", 2, {"as": "run", "with": "drone-1"}, {"lot": "trip-1", **aurora}),
                              event("y", "begin", 2, {"as": "plant", "goods": [goods("drone", 1)], "from": aurora}, {"lot": "drone-1", **aurora}),
                              event("z", "spend", 2, {"by": [{**CASH, "amount": "100"}], "into": [{"as": "fee"}]}, aurora)])
        self.assertEqual([entry["id"] for entry in launched[-3:]], ["y", "a", "z"])
        self.assertEqual(balances(launched, {"count"})["count memo:open:busy aurora drone-1"], 1)

    def test_the_terms_of_a_loan_come_before_its_end(self):
        ship = event("s", "buy", 1, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "30000"}], "by": [CASH]}, {"place": "aurora"})
        story = [("collect", {"from": [{"as": "borrowed"}], "to": [{**CASH, "amount": "500"}]}), ("amend", {"dueMs": "90", "pledged": ["ship-1"]}),
                 ("pay", {"from": [CASH], "to": [{"as": "borrowed", "amount": "500"}]})]
        for names in permutations("xyz"):
            rows = [event(name, kind, 5, data, {"lot": "loan-1", "party": "bank"}) for name, (kind, data) in zip(names, story)]
            with self.subTest(names=names):
                entries = self.book([START, ship, *rows])
                self.assertEqual([entry["id"] for entry in entries[-3:]], list(names))
                self.expect(entries, {}, "count", "clock")
                self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 70000, "cr asset:plant aurora hauler ship-1": 30000})

    def test_run_gives_its_fuel_wear_and_labour_to_what_it_lands(self):
        entries = self.book([
            START,
            event("b", "buy", 1, {"goods": [goods("fuel", 10, 500)], "plant": [{"lot": "ship-1", "item": "hauler", "amount": "1100",
                   "life": {"in": "hours", "units": "10"}, "residual": "100"}], "by": [CASH]}, {"place": "aurora"}),
            event("r", "begin", 2, {"as": "run"}, {"lot": "run-1", "place": "quarry", "purpose": "ore"}),
            event("f", "use", 3, {"goods": [goods("fuel", 4)], "from": {"place": "aurora"}, "into": [{"to": "run-1", "as": "fuel"}]}),
            event("w", "wear", 3, {"units": "2", "into": [{"to": "run-1", "as": "wear"}]}, {"lot": "ship-1"}),
            event("y", "yield", 4, {"goods": [goods("ore", 40)], "final": True, "to": {"place": "foundry"}}, {"lot": "run-1", "actor": "pilot-1"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 98400, "cr asset:stock aurora fuel": 300,
            "cr asset:plant aurora hauler ship-1": 1100, "cr asset:wear aurora hauler ship-1": -200, "cr asset:stock foundry ore": 400,
            "cr memo:life:end ship-1": 100, "cr memo:contra ship-1": -100})
        self.expect(entries, {"item:ore held:free foundry": 40, "item:ore in:mined foundry run-1 ore pilot-1": -40}, "item:ore", "unpriced:ore")
        self.expect(entries, {"life:hours memo:life ship-1": 8, "life:hours memo:contra ship-1": -8})

    def test_run_carries_goods_and_adds_its_cost(self):
        entries = self.book([
            START,
            event("b", "buy", 1, {"goods": [goods("ore", 10, 600), goods("fuel", 1, 80)], "by": [CASH]}, {"place": "quarry"}),
            event("r", "begin", 2, {"as": "run", "goods": [goods("ore", 10)], "from": {"place": "quarry"}}, {"lot": "run-1"}),
            event("f", "use", 3, {"goods": [goods("fuel", 1)], "from": {"place": "quarry"}}, {"lot": "run-1"}),
            event("y", "yield", 4, {"how": "landed", "goods": [goods("ore", 10)], "final": True, "to": {"place": "foundry"}}, {"lot": "run-1"})])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99320, "cr asset:stock foundry ore": 680})
        self.expect(entries, {"item:ore held:free foundry": 10, "item:ore in:bought quarry": -10}, "item:ore")

    def test_use_goes_to_expense_lots_and_assets(self):
        entries = self.book([
            START,
            event("b", "buy", 1, {"goods": [goods("fuel", 10, 1000), goods("kit", 3, 90)], "plant": [{"lot": "ship-1", "item": "hauler", "amount": "500"}],
                                  "by": [CASH]}, {"place": "aurora"}),
            event("u", "use", 2, {"goods": [goods("fuel", 3)], "into": [{"as": "fuel", "purpose": "haul", "weight": "2"},
                                                                       {"as": "aid", "purpose": "rescue", "weight": "1"}]}, {"place": "aurora"}),
            event("r", "use", 3, {"goods": [goods("kit", 1)], "into": [{"as": "upkeep"}]}, {"place": "aurora", "lot": "ship-1"}),
            event("i", "use", 4, {"goods": [goods("kit", 2)]}, {"place": "aurora", "lot": "ship-1"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 98410, "cr asset:stock aurora fuel": 700,
            "cr expense:fuel aurora fuel haul": 200, "cr expense:aid aurora fuel rescue": 100, "cr expense:upkeep aurora kit ship-1": 30,
            "cr asset:plant aurora hauler ship-1": 560})
        self.expect(entries, {
            "item:fuel held:free aurora": 7, "item:fuel in:bought aurora": -10, "item:fuel out:used aurora haul": 2,
            "item:fuel out:given aurora rescue": 1, "item:kit in:bought aurora": -3, "item:kit out:used aurora ship-1": 1,
            "item:kit out:spent aurora ship-1": 2})

    def test_spend_paid_accrued_prepaid_and_shared(self):
        entries = self.book([
            START,
            event("p", "pay", 1, {"from": [CASH], "to": [{"as": "advance", "lot": "policy-1", "party": "insurer", "amount": "700"}]}),
            event("a", "spend", 2, {"by": [{"as": "advance", "lot": "policy-1", "amount": "100"}], "into": [{"as": "premium"}]}, {"party": "insurer"}),
            event("b", "spend", 3, {"by": [{"as": "payable", "lot": "bill-9", "amount": "1001"}],
                                    "into": [{"as": "upkeep", "purpose": "aurora", "weight": "2"}, {"as": "upkeep", "purpose": "borealis", "weight": "1"}]},
                  {"party": "kestrel"}),
            event("c", "spend", 4, {"by": [CASH], "into": [{"as": "fee", "amount": "25"}]})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99275, "cr asset:advance policy-1 insurer": 600,
            "cr expense:premium insurer": 100, "cr liability:payable bill-9 kestrel": -1001, "cr expense:upkeep aurora kestrel": 667,
            "cr expense:upkeep borealis kestrel": 334, "cr expense:fee": 25})

    def test_change_comes_back_and_a_service_carries_a_fee(self):
        entries = self.book([
            START, event("j", "begin", 1, {"as": "job", "cash": [{"place": "treasury", "amount": "900"}]}, {"lot": "job-1", "place": "foundry"}),
            event("f", "spend", 2, {"by": [{"as": "escrow", "amount": "900"}], "into": [{"to": "job-1", "as": "fee"}], "back": [{**CASH, "amount": "200"}]}, {"lot": "job-1"}),
            event("g", "earn", 3, {"services": [{"as": "guest", "amount": "8400"}], "charges": [{"as": "fee", "amount": "40"}], "by": [CASH]},
                  {"place": "aurora", "party": "guests"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 107660, "cr asset:wip:fee foundry job-1": 700,
            "cr revenue:service:guest aurora guests": -8400, "cr expense:fee aurora guests": 40})

    def test_build_improve_wear_impair_and_sell_plant(self):
        entries = self.book([
            START,
            event("o", "begin", 1, {"as": "build"}, {"lot": "dock-build", "place": "aurora", "purpose": "docks"}),
            event("s", "spend", 2, {"by": [CASH], "into": [{"to": "dock-build", "amount": "900"}]}),
            event("y", "yield", 3, {"plant": [{"lot": "dock-1", "item": "dock", "life": {"in": "days", "units": "10"}}], "final": True}, {"lot": "dock-build"}),
            event("w", "wear", 4, {"units": "4", "into": [{"as": "wear", "weight": "3"}, {"as": "idle", "weight": "1"}]}, {"lot": "dock-1", "purpose": "docks"}),
            event("i", "spend", 5, {"by": [CASH], "into": [{"to": "dock-1", "amount": "60"}]}),
            event("a", "amend", 6, {"life": {"in": "days", "units": "20"}, "residual": "100"}, {"lot": "dock-1"}),
            event("x", "wear", 7, {"units": "5", "into": [{"as": "wear"}]}, {"lot": "dock-1"}),
            event("m", "impair", 8, {"plant": [{"lot": "dock-1", "item": "dock", "amount": "75"}], "cause": "storm"}, {"place": "aurora"}),
            event("z", "sell", 9, {"plant": [{"lot": "dock-1", "item": "dock", "amount": "500"}], "by": [CASH]}, {"place": "aurora", "party": "vega"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99540, "cr expense:wear aurora dock-1 docks": 270,
            "cr expense:idle aurora dock-1 docks": 90, "cr expense:wear aurora dock-1": 125,
            "cr expense:impairment:storm aurora dock dock-1": 75, "cr revenue:gain aurora dock dock-1 vega": -100})
        self.expect(entries, {"item:dock in:made aurora dock-1 docks": -1, "item:dock out:sold aurora dock-1 vega": 1}, "item:dock", "life:days")

    def test_plant_sold_at_a_loss_and_destroyed(self):
        entries = self.book([
            START,
            event("b", "buy", 1, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "1000", "life": {"in": "trips", "units": "4"}},
                                            {"lot": "ship-2", "item": "hauler", "amount": "800"}], "by": [CASH]}, {"place": "aurora"}),
            event("w", "wear", 2, {"units": "1", "into": [{"as": "wear"}]}, {"lot": "ship-1"}),
            event("s", "sell", 3, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "600"}], "by": [CASH]}, {"place": "aurora"}),
            event("l", "lose", 4, {"cause": "piracy", "plant": [{"lot": "ship-2", "item": "hauler"}]}, {"place": "aurora", "actor": "pilot-1"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 98800, "cr expense:wear aurora ship-1": 250,
            "cr expense:impairment:disposal aurora hauler ship-1": 150, "cr expense:loss:piracy aurora hauler ship-2 pilot-1": 800})

    def test_new_terms_change_what_later_use_costs(self):
        ship = {"lot": "ship-1", "item": "scout", "amount": "100", "life": {"in": "jumps", "units": "10"}}
        wear = lambda name, time: event(name, "wear", time, {"units": "5", "into": [{"as": "wear"}]}, {"lot": "ship-1"})
        fleet = lambda terms, *more: self.book([
            START, event("b", "buy", 1, {"plant": [ship], "by": [CASH]}, {"place": "aurora"}), wear("w", 2),
            event("t", "amend", 3, terms, {"lot": "ship-1"}), *more])
        worn = lambda entries: balances(entries)["cr asset:wear aurora scout ship-1"]
        self.assertEqual(worn(fleet({"residual": "20"}, wear("x", 4))), -(50 + 30))
        self.assertEqual(worn(fleet({"life": {"in": "jumps", "units": "10"}}, wear("x", 4))), -(50 + 25))
        self.expect(fleet({"life": {"in": "days", "units": "30"}}), {"life:days memo:life ship-1": 30, "life:days memo:contra ship-1": -30}, "life:days", "life:jumps")

    def test_a_debt_is_agreed_a_payment_is_observed_and_one_lot_has_one_due_date(self):
        bill = lambda name, time, due, lot="bill-1": event(name, "spend", time, {"by": [{"as": "payable", "lot": lot, "amount": "40", "dueMs": str(due)}], "into": [{"as": "upkeep"}]}, {"party": "kestrel"})
        pay = lambda name, time, amount: event(name, "pay", time, {"from": [{**CASH, "amount": amount}], "to": [{"as": "payable", "lot": "bill-1"}]}, {"party": "kestrel"})
        first, moved = [START, bill("a", 1, 900)], event("m", "amend", 2, {"dueMs": "500"}, {"lot": "bill-1"})
        entries = self.book([*first, bill("b", 2, 900), bill("c", 3, 700, "bill-2"), pay("p", 4, "50")])
        self.assertEqual([[move["basis"] for move in entry["moves"] if move["unit"] == "cr"] for entry in entries[1:]], [["agreed"], ["agreed"], ["agreed"], ["observed"]])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99950, "cr liability:payable bill-1 kestrel": -30, "cr liability:payable bill-2 kestrel": -40, "cr expense:upkeep kestrel": 120,
            "clock memo:due bill-1 kestrel": 900, "clock memo:contra bill-1": -900, "clock memo:due bill-2 kestrel": 700, "clock memo:contra bill-2": -700})
        for between in ([pay("p", 2, "40")], [moved]):
            self.expect(self.book([*first, *between, bill("b", 3, 500)]), {"clock memo:due bill-1 kestrel": 500, "clock memo:contra bill-1": -500})
        for due in (899, 901):
            self.refuse([*first, bill("b", 2, due)], "b: bill-1 falls due at 900. Give this part a lot of its own, or change the date with amend")

    def terms(self, *rows):
        return {key: amount for key, amount in balances(self.book([START, *rows])).items() if "memo:" in key and "memo:contra" not in key}

    def test_what_builds_up_evenly_stands_beside_its_end_until_the_debt_is_settled(self):
        at, note = {"party": "vega", "lot": "note-1"}, {"lot": "note-1"}
        story = [event("a", "pay", 100, {"from": [{**CASH, "amount": "10000"}], "to": [{"as": "lent", "dueMs": "1000", "evenly": "900"}]}, at),
                 event("b", "earn", 400, {"services": [{"as": "interest"}], "by": [{"as": "receivable", "amount": "300"}]}, at),
                 event("c", "amend", 500, {"dueMs": "2000"}, note), event("d", "amend", 600, {"evenly": "900"}, note), event("e", "amend", 700, {"evenly": "50", "dueMs": "3000"}, note),
                 event("f", "collect", 800, {"from": [{"as": "lent"}], "to": [{**CASH, "amount": "10000"}]}, at),
                 event("g", "collect", 900, {"from": [{"as": "receivable"}], "to": [{**CASH, "amount": "300"}]}, at)]
        stands = lambda due, amount: {"clock memo:due note-1 vega": due, "cr memo:life:evenly note-1": amount}
        wanted = [stands(1000, 900), stands(1000, 900), stands(2000, 900), stands(2000, 900), stands(3000, 50), stands(3000, 50), {}]
        for count, terms in enumerate(wanted, 1):
            with self.subTest(events=count):
                self.assertEqual(self.terms(*story[:count]), terms)
        anew = self.book([START, *story[:4]])[-1]["moves"]
        self.assertEqual([(move["amount"], move["from"]["account"], move["to"]["account"], move["basis"]) for move in anew],
                         [("900", "memo:life:evenly", "memo:contra", "agreed"), ("900", "memo:contra", "memo:life:evenly", "agreed")])
        self.assertEqual(self.terms(story[0], event("z", "amend", 500, {"dueMs": "0", "evenly": "0"}, note)), {})
        self.assertEqual(self.terms(story[0], event("z", "amend", 1200, {"dueMs": "900"}, note)), stands(900, 900))

    def test_time_that_is_sold_and_pay_for_staying_build_up_evenly_too(self):
        berth, stay = {"party": "vega", "lot": "berth-1"}, {"party": "pilot-2", "lot": "stay-2"}
        sold = event("a", "collect", 100, {"from": [{"as": "unearned", "dueMs": "3100", "evenly": "6000"}], "to": [CASH | {"amount": "6000"}]}, berth)
        used = lambda name, time, amount: event(name, "earn", time, {"services": [{"as": "berth"}], "by": [{"as": "unearned", "amount": str(amount)}]}, berth)
        stands = {"clock memo:due berth-1 vega": 3100, "cr memo:life:evenly berth-1": 6000}
        self.assertEqual([self.terms(sold), self.terms(sold, used("b", 1100, 2000)), self.terms(sold, used("b", 1100, 2000), used("c", 3100, 4000))], [stands, stands, {}])
        promise = event("a", "begin", 100, {"as": "contract", "committed": "8400", "evenly": "8400", "dueMs": "2900"}, stay)
        paid = event("b", "spend", 800, {"by": [{"as": "payable", "amount": "2100"}], "into": [{"as": "labor"}]}, stay)
        over = event("c", "close", 900, {}, {"lot": "stay-2"})
        stands = {"count memo:open:contract stay-2 pilot-2": 1, "clock memo:due stay-2 pilot-2": 2900, "cr memo:life:evenly stay-2": 8400}
        self.assertEqual([self.terms(promise), self.terms(promise, paid), self.terms(promise, paid, over)],
                         [{**stands, "cr memo:committed stay-2 pilot-2": 8400}, {**stands, "cr memo:committed stay-2 pilot-2": 8400 - 2100}, {}])

    def test_a_claim_that_changes_hands_takes_new_terms(self):
        lend = event("a", "pay", 100, {"from": [{**CASH, "amount": "10000"}], "to": [{"as": "lent", "dueMs": "1000", "evenly": "900"}]}, {"party": "vega", "lot": "note-1"})
        over = lambda **terms: event("b", "apply", 500, {"from": [{"as": "lent", "amount": "10000"}], "to": [{"as": "lent", "party": "kestrel", **terms}]}, {"party": "vega", "lot": "note-1"})
        self.assertEqual(self.terms(lend, over()), {})
        self.assertEqual(self.terms(lend, over(dueMs="2000")), {"clock memo:due note-1 kestrel": 2000, "cr memo:life:evenly note-1": 900})

    def test_a_new_ship_stands_where_the_event_says_it_goes(self):
        aurora, borealis = {"place": "aurora"}, {"to": {"place": "borealis"}}
        ship = [{"lot": "ship-1", "item": "hauler", "amount": "8000"}]
        dock = [event("s", "begin", 1, {"as": "build"}, {"lot": "site-1", **aurora}), event("f", "spend", 2, {"by": [{**CASH, "amount": "8000"}], "into": [{"to": "site-1", "as": "fee"}]})]
        for before, kind, data, at, cost, source in (
                ([], "buy", {"plant": ship, "by": [CASH]}, {**aurora, "party": "vega"}, "cr asset:cash treasury", "item:hauler in:bought borealis ship-1 vega"),
                ([], "gain", {"how": "contributed", "plant": ship}, {**aurora, "party": "pilot-6"}, "cr equity:contributed pilot-6", "item:hauler in:given borealis ship-1 pilot-6"),
                (dock, "yield", {"plant": [{"lot": "ship-1", "item": "hauler"}], "final": True}, {"lot": "site-1"}, "cr asset:cash treasury", "item:hauler in:made borealis ship-1")):
            with self.subTest(kind):
                there = balances(self.book([START, *before, event("x", kind, 3, {**data, **borealis}, at)]))
                paid = {**there, "cr asset:cash treasury": there["cr asset:cash treasury"] - 100000}
                self.assertEqual({key: paid[key] for key in (cost, source, "cr asset:plant borealis hauler ship-1", "item:hauler held:service borealis ship-1")},
                                 {cost: -8000, source: -1, "cr asset:plant borealis hauler ship-1": 8000, "item:hauler held:service borealis ship-1": 1})
                own = {**data, **borealis, "plant": [{**data["plant"][0], "place": "quarry"}]}
                self.assertEqual(balances(self.book([START, *before, event("x", kind, 3, own, at)]))["item:hauler held:service quarry ship-1"], 1)

    def test_reserves_keep_cash_and_stock_apart(self):
        rows = [
            START, event("b", "buy", 1, {"goods": [goods("fuel", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
            event("r", "begin", 2, {"as": "reserve", "cash": [{"place": "treasury", "amount": "10000"}], "goods": [goods("fuel", 4)], "from": {"place": "aurora"}},
                  {"lot": "storm-1", "place": "aurora", "purpose": "safety"}),
            event("s", "spend", 3, {"by": [{"as": "escrow", "lot": "storm-1", "amount": "600"}], "into": [{"as": "upkeep"}]}, {"place": "aurora"}),
            event("m", "move", 4, {"cash": [{"amount": "250"}], "from": {"place": "treasury"}, "to": {"lot": "storm-1"}}),
            event("u", "use", 5, {"goods": [goods("fuel", 1, lot="storm-1")], "into": [{"as": "fuel"}]}, {"place": "aurora"})]
        entries = self.book(rows)
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 88750, "cr asset:restricted aurora storm-1": 9650, "cr expense:upkeep aurora": 600,
            "cr asset:stock aurora fuel": 900, "cr expense:fuel aurora fuel": 100})
        self.expect(entries, {"item:fuel in:bought aurora": -10, "item:fuel held:free aurora": 6, "item:fuel held:reserved aurora storm-1": 3,
                              "item:fuel out:used aurora": 1})
        rows.append(event("c", "close", 6, {"to": {"place": "aurora"}, "cash": [{"place": "treasury"}]}, {"lot": "storm-1"}))
        self.expect(self.book(rows), {"cr equity:opening": -100000, "cr asset:cash treasury": 98400, "cr expense:upkeep aurora": 600,
                                      "cr asset:stock aurora fuel": 900, "cr expense:fuel aurora fuel": 100})

    def test_a_ship_wears_improves_and_loses_value_by_the_jump(self):
        at = {"lot": "ship-1", "purpose": "patrol"}
        jumps = lambda name, time, units: event(name, "wear", time, {"units": str(units), "into": [{"as": "wear"}]}, at)
        entries = self.book([
            START,
            event("b", "buy", 1, {"plant": [{"lot": "ship-1", "item": "scout", "amount": "15000", "residual": "1000", "life": {"in": "jumps", "units": "14"}}],
                                  "by": [CASH]}, {"place": "aurora"}),
            jumps("w1", 2, 3),
            event("r", "spend", 3, {"by": [{**CASH, "amount": "500"}], "into": [{"as": "upkeep"}]}, at),
            event("i", "spend", 4, {"by": [{**CASH, "amount": "2000"}], "into": [{"to": "ship-1"}]}, at),
            event("a", "amend", 4, {"life": {"in": "jumps", "units": "13"}}, at),
            jumps("w2", 5, 2),
            event("d", "impair", 6, {"cause": "damage", "plant": [{"lot": "ship-1", "amount": "1100"}]}),
            jumps("w3", 7, 1)])
        worn = [sum(int(m["amount"]) for m in e["moves"] if m["from"]["account"] == "asset:wear") for e in entries if e["kind"] in ("wear", "impair")]
        self.assertEqual(worn, [3000, 2000, 1100, 900])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 82500, "cr asset:plant aurora scout ship-1": 17000,
            "cr asset:wear aurora scout ship-1": -7000, "cr expense:wear aurora ship-1 patrol": 5900, "cr expense:upkeep aurora ship-1 patrol": 500,
            "cr expense:impairment:damage aurora scout ship-1": 1100, "cr memo:life:end ship-1": 1000, "cr memo:contra ship-1": -1000})
        self.expect(entries, {"life:jumps memo:life ship-1": 10, "life:jumps memo:contra ship-1": -10})

    def test_a_ship_moves_between_own_places_at_its_carrying_value(self):
        rows = [
            START,
            event("b", "buy", 1, {"plant": [{"lot": "ship-1", "item": "scout", "amount": "900", "life": {"in": "jumps", "units": "9"}}], "by": [CASH]}, {"place": "aurora"}),
            event("w", "wear", 2, {"units": "2", "into": [{"as": "wear"}]}, {"lot": "ship-1"}),
            event("m", "move", 3, {"plant": [{"lot": "ship-1"}], "to": {"place": "borealis"}})]
        entries = self.book(rows)
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99100, "cr asset:plant borealis scout ship-1": 900,
            "cr asset:wear borealis scout ship-1": -200, "cr expense:wear aurora ship-1": 200})
        self.expect(entries, {"item:scout in:bought aurora ship-1": -1, "item:scout held:service borealis ship-1": 1})
        sold = self.book(rows + [event("s", "sell", 4, {"plant": [{"lot": "ship-1", "amount": "650"}], "by": [CASH]}, {"party": "vega"})])
        self.expect(sold, {"cr equity:opening": -100000, "cr asset:cash treasury": 99750, "cr expense:wear aurora ship-1": 200,
                           "cr expense:impairment:disposal borealis scout ship-1 vega": 50})
        self.expect(sold, {"item:scout in:bought aurora ship-1": -1, "item:scout out:sold borealis ship-1 vega": 1})

    def test_an_asset_is_scrapped_taken_apart_or_not_found(self):
        scouts = [{"lot": f"ship-{i}", "item": "scout", "amount": amount, **({"life": {"in": "jumps", "units": "9"}} if i == 1 else {})}
                  for i, amount in ((1, "900"), (2, "500"), (3, "400"), (4, "300"))]
        rows = [
            START, event("b", "buy", 1, {"plant": scouts, "by": [CASH]}, {"place": "aurora"}),
            event("w", "wear", 2, {"units": "2", "into": [{"as": "wear"}]}, {"lot": "ship-1"}),
            event("x", "close", 3, {"into": [{"as": "disposal"}]}, {"lot": "ship-1"}),
            event("j", "begin", 3, {"as": "job"}, {"lot": "scrap-1", "place": "aurora"}),
            event("y", "close", 4, {"into": [{"to": "scrap-1"}]}, {"lot": "ship-2"}),
            event("z", "yield", 4, {"goods": [goods("steel", 20)], "final": True}, {"lot": "scrap-1"}),
            event("c", "count", 5, {"goods": [goods("scout", 0, lot="ship-3"), goods("scout", 1, lot="ship-4")]})]
        entries = self.book(rows)
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 97900, "cr expense:wear aurora ship-1": 200,
            "cr expense:impairment:disposal aurora scout ship-1": 700, "cr asset:stock aurora steel": 500,
            "cr equity:unidentified aurora scout ship-3": 400, "cr asset:plant aurora scout ship-4": 300})
        self.expect(entries, {
            "item:scout in:bought aurora ship-1": -1, "item:scout in:bought aurora ship-2": -1, "item:scout in:bought aurora ship-3": -1,
            "item:scout in:bought aurora ship-4": -1, "item:scout out:used aurora ship-1": 1, "item:scout out:spent aurora scrap-1": 1,
            "item:scout out:missing aurora ship-3": 1, "item:scout held:service aurora ship-4": 1, "item:scout memo:counted aurora scout ship-4": 1,
            "item:scout memo:contra ship-4": -1, "count memo:counted aurora scout ship-3": 1, "count memo:contra ship-3": -1,
            "count memo:counted aurora scout ship-4": 1, "count memo:contra ship-4": -1})
        self.assertEqual(open_items(entries), {"c:1": ("missing", 400)})
        learned = event("l", "spend", 5, {"by": [{"as": "gap", "of": "c", "place": "aurora", "item": "scout", "lot": "ship-3", "amount": "400"}],
                                          "into": [{"as": "loss:raid", "place": "aurora", "item": "scout", "lot": "ship-3"}]}, known=9)
        self.assertEqual(open_items(self.book(rows + [learned])), {})

    def test_wear_so_far_is_one_share_of_the_life_used(self):
        ship = {"lot": "ship-1", "item": "scout", "amount": "10", "life": {"in": "jumps", "units": "6"}}
        rows = lambda steps: [START, event("b", "buy", 1, {"plant": [ship], "by": [CASH]}, {"place": "aurora"})] + [
            event(f"w{i}", "wear", 2 + i, {"units": str(units), "into": [{"as": "wear"}]}, {"lot": "ship-1"}) for i, units in enumerate(steps)]
        worn = lambda entries: [int(m["amount"]) for e in entries for m in e["moves"] if m["from"]["account"] == "asset:wear"]
        self.assertEqual(worn(self.book(rows([1] * 6))), [2, 1, 2, 2, 1, 2])
        self.assertEqual(worn(self.book(rows([2, 4]))), [3, 7])
        self.assertEqual(worn(self.book(rows([4, 9]))), [7, 3])

    def test_modules_are_fitted_taken_off_and_go_with_the_ship(self):
        rows = [
            START,
            event("b", "buy", 1, {"goods": [goods("laser", 4, 400), goods("shield", 1, 70)], "plant": [
                {"lot": "ship-1", "item": "scout", "amount": "900", "life": {"in": "jumps", "units": "9"}}], "by": [CASH]}, {"place": "aurora"}),
            event("f", "move", 2, {"goods": [goods("laser", 3), goods("shield", 1)], "to": {"lot": "ship-1"}}, {"place": "aurora", "actor": "pilot-1"}),
            event("w", "wear", 3, {"units": "2", "into": [{"as": "wear"}]}, {"lot": "ship-1"}),
            event("o", "move", 4, {"goods": [goods("laser", 1)], "from": {"lot": "ship-1"}, "to": {"place": "aurora"}})]
        entries = self.book(rows)
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 98630, "cr asset:plant aurora scout ship-1": 900,
            "cr asset:wear aurora scout ship-1": -200, "cr asset:plant aurora laser ship-1": 200, "cr asset:plant aurora shield ship-1": 70,
            "cr asset:stock aurora laser": 200, "cr expense:wear aurora ship-1": 200})
        self.expect(entries, {
            "item:laser in:bought aurora": -4, "item:laser held:free aurora": 2, "item:laser held:service aurora ship-1": 2,
            "item:shield in:bought aurora": -1, "item:shield held:service aurora ship-1": 1, "item:scout in:bought aurora ship-1": -1,
            "item:scout held:service aurora ship-1": 1}, "item:laser", "item:shield", "item:scout")
        wide = balances(self.book(rows, pools="entity"))
        self.assertEqual((wide["cr asset:plant aurora laser ship-1"], wide["cr asset:stock laser"]), (200, 200))
        away = self.book(rows + [event("m", "move", 5, {"plant": [{"lot": "ship-1"}], "to": {"place": "quarry"}}),
                                 event("c", "count", 6, {"goods": [goods("laser", 1, lot="ship-1"), goods("scout", 1, lot="ship-1")]})])
        self.expect(away, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 98630, "cr asset:plant quarry scout ship-1": 900,
            "cr asset:wear quarry scout ship-1": -200, "cr asset:plant quarry laser ship-1": 100, "cr asset:plant quarry shield ship-1": 70,
            "cr equity:unidentified quarry laser ship-1": 100, "cr asset:stock aurora laser": 200, "cr expense:wear aurora ship-1": 200})
        lost = self.book(rows + [event("l", "lose", 5, {"cause": "raid", "plant": [{"lot": "ship-1"}]}, {"actor": "pilot-1"})])
        self.expect(lost, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 98630, "cr asset:stock aurora laser": 200,
            "cr expense:wear aurora ship-1": 200, "cr expense:loss:raid aurora scout ship-1 pilot-1": 700 + 200 + 70})
        self.expect(lost, {"item:laser in:bought aurora": -4, "item:laser held:free aurora": 2, "item:laser out:lost aurora ship-1 pilot-1": 2})
        sold = self.book(rows + [event("s", "sell", 5, {"plant": [{"lot": "ship-1", "amount": "1000"}], "by": [CASH]}, {"party": "vega"})])
        self.assertEqual({key: value for key, value in balances(sold, ["cr"]).items() if "revenue" in key or "asset:plant" in key},
                         {"cr revenue:gain aurora scout ship-1 vega": -30})

    def test_a_drone_is_launched_used_and_picked_up(self):
        rows = [
            START, event("b", "buy", 1, {"goods": [goods("drone", 3, 300)], "by": [CASH]}, {"place": "aurora"}),
            event("l", "begin", 2, {"as": "plant", "goods": [goods("drone", 1)], "life": {"in": "hours", "units": "10"}}, {"lot": "drone-1", "place": "aurora"}),
            event("k", "begin", 2, {"as": "plant", "goods": [goods("drone", 1)]}, {"lot": "drone-2", "place": "aurora"}),
            event("w", "wear", 3, {"units": "4", "into": [{"as": "wear"}]}, {"lot": "drone-1"})]
        entries = self.book(rows)
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99700, "cr asset:stock aurora drone": 100, "cr asset:plant aurora drone drone-1": 100,
            "cr asset:plant aurora drone drone-2": 100, "cr asset:wear aurora drone drone-1": -40, "cr expense:wear aurora drone-1": 40})
        self.expect(entries, {"item:drone in:bought aurora": -3, "item:drone held:free aurora": 1, "item:drone held:service aurora drone-1": 1,
                              "item:drone held:service aurora drone-2": 1})
        back = self.book(rows + [event("c", "close", 4, {"to": {"place": "aurora"}}, {"lot": "drone-1"}),
                                 event("d", "lose", 5, {"cause": "decay", "plant": [{"lot": "drone-2"}]})])
        self.expect(back, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99700, "cr asset:stock aurora drone": 160, "cr expense:wear aurora drone-1": 40,
            "cr expense:loss:decay aurora drone drone-2": 100})
        self.expect(back, {"item:drone in:bought aurora": -3, "item:drone held:free aurora": 2, "item:drone out:lost aurora drone-2": 1},
                    "item:drone", "life:hours", "count")

    def test_an_asset_becomes_its_parts(self):
        station = [
            START, event("b", "buy", 1, {"goods": [goods("core", 1, 6000)], "by": [CASH]}, {"place": "borealis"}),
            event("o", "begin", 2, {"as": "build"}, {"lot": "station-build", "place": "borealis"}),
            event("u", "use", 3, {"goods": [goods("core", 1)], "from": {"place": "borealis"}}, {"lot": "station-build"}),
            event("f", "spend", 3, {"by": [{**CASH, "amount": "10000"}]}, {"lot": "station-build"}),
            event("y", "yield", 4, {"plant": [{"lot": "station-1", "item": "station"}], "final": True}, {"lot": "station-build"})]
        taken = event("t", "yield", 9, {"goods": [goods("core", 1, 6000)], "into": [{"as": "disposal"}], "final": True}, {"lot": "station-1"})
        entries = self.book(station + [taken])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 84000, "cr asset:stock borealis core": 6000,
            "cr expense:impairment:disposal borealis station-1": 10000})
        self.expect(entries, {
            "item:core in:bought borealis": -1, "item:core out:spent borealis station-build": 1, "item:core in:salvaged borealis station-1": -1,
            "item:core held:free borealis": 1, "item:station in:made borealis station-1": -1, "item:station out:spent borealis station-1": 1},
            "item:core", "item:station")
        shared = {"goods": [goods("core", 1), goods("plate", 5)], "final": True}
        entries = self.book(station + [event("t", "yield", 9, shared, {"lot": "station-1"})], quotes=[quote("core", 30000), quote("plate", 2000)])
        self.assertEqual({key: value for key, value in balances(entries, ["cr"]).items() if "stock" in key},
                         {"cr asset:stock borealis core": 12000, "cr asset:stock borealis plate": 4000})

    def test_a_captured_ship_costs_what_the_trip_cost(self):
        entries = self.book([
            START, event("r", "begin", 1, {"as": "run"}, {"lot": "raid-1", "place": "aurora", "purpose": "war"}),
            event("s", "spend", 2, {"by": [{**CASH, "amount": "80"}], "into": [{"to": "raid-1", "as": "supplies"}]}),
            event("y", "yield", 3, {"how": "looted", "plant": [{"lot": "ship-9", "item": "scout", "weight": "300"}],
                                    "goods": [goods("ore", 5)], "final": True, "to": {"place": "aurora"}}, {"lot": "raid-1", "party": "vega"})], quotes=[quote("ore", 20)])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99920, "cr asset:plant aurora scout ship-9": 60,
                              "cr asset:stock aurora ore": 20})
        self.expect(entries, {"item:scout in:looted aurora ship-9 war vega": -1, "item:scout held:service aurora ship-9": 1,
                              "item:ore in:looted aurora raid-1 war vega": -5, "item:ore held:free aurora": 5}, "item:scout", "item:ore")

    def test_barter_moves_cost_and_makes_no_profit(self):
        stock = [START, event("b", "buy", 1, {"goods": [goods("ore", 20, 8000)], "by": [CASH]}, {"place": "foundry"})]
        swap = event("x", "buy", 2, {"goods": [goods("plate", 8)], "give": [goods("ore", 10)], "by": [{**CASH, "amount": "1000"}]},
                     {"place": "foundry", "party": "vega"})
        entries = self.book(stock + [swap])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 91000, "cr asset:stock foundry ore": 4000,
                              "cr asset:stock foundry plate": 5000})
        self.expect(entries, {"item:ore in:bought foundry": -20, "item:ore out:sold foundry vega": 10, "item:ore held:free foundry": 10,
                              "item:plate in:bought foundry vega": -8, "item:plate held:free foundry": 8})
        rich = event("x", "buy", 2, {"goods": [goods("plate", 3), goods("gas", 3)], "give": [goods("ore", 10)],
                                     "back": [{**CASH, "amount": "4500"}]}, {"place": "foundry", "party": "vega"})
        self.expect(self.book(stock + [rich]), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 96500, "cr asset:stock foundry ore": 4000, "cr revenue:goods foundry ore vega": -500})
        poor = {**rich, "data": {**rich["data"], "back": [{**CASH, "amount": "1000"}]}}
        self.expect(self.book(stock + [poor], quotes=[quote("plate", 200, side="ask"), quote("gas", 100, side="ask")]), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 93000, "cr asset:stock foundry ore": 4000, "cr asset:stock foundry plate": 2000,
            "cr asset:stock foundry gas": 1000})

    def test_a_swap_takes_goods_on_two_lines_out_of_one_pool(self):
        stock = [START, event("b", "buy", 1, {"goods": [goods("ore", 20, 8000)], "by": [CASH]}, {"place": "foundry"})]
        swap = lambda time, *given: event("x", "buy", time, {"goods": [goods("plate", 3)], "give": list(given)}, {"place": "foundry", "party": "vega"})
        self.expect(self.book([*stock, swap(2, goods("ore", 10), goods("ore", 6, purpose="trade"))]), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 92000, "cr asset:stock foundry ore": 1600, "cr asset:stock foundry plate": 6400})
        self.expect(self.book([*stock, swap(2, goods("ore", 10), goods("ore", 10))]), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 92000, "cr asset:stock foundry plate": 8000})
        ask = event("k", "begin", 1, {"as": "ask", "goods": [goods("ore", 10)], "from": {"place": "foundry"}}, {"lot": "ask-1", "place": "foundry"})
        self.expect(self.book([*stock, ask, swap(2, goods("ore", 10, lot="ask-1"), goods("ore", 6))]), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 92000, "cr asset:stock foundry ore": 1600, "cr asset:stock foundry plate": 6400})
        gone = event("n", "gap", 2, {"how": "missing", "goods": [goods("ore", 10)]}, {"place": "foundry"})
        self.expect(self.book([*stock, gone, swap(2, goods("ore", 6, of="n"), goods("ore", 4, of="n"))]), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 92000, "cr asset:stock foundry ore": 4000, "cr asset:stock foundry plate": 4000})
        self.refuse([*stock, gone, swap(2, goods("ore", 6, of="n"), goods("ore", 5, of="n"))], "x: n leaves only 4 missing here")

    def test_barter_hands_on_what_nobody_knows(self):
        rows = [
            START, event("b", "buy", 1, {"goods": [goods("ore", 6, 60), goods("gas", 5, 50)], "by": [CASH]}, {"place": "foundry"}),
            event("g", "gain", 1, {"how": "given", "goods": [goods("ore", 4, None)]}, {"place": "foundry"})]
        ship = self.book([*rows, event("x", "buy", 2, {"plant": [{"lot": "ship-1", "item": "scout"}], "give": [goods("ore", 5), goods("gas", 5)]}, {"place": "foundry", "party": "vega"})])
        self.expect(ship, {"cr equity:opening": -100000, "cr asset:cash treasury": 99890, "cr asset:stock foundry ore": 30, "cr asset:plant foundry scout ship-1": 30 + 50})
        self.expect(ship, {"unpriced:scout in:bought foundry ship-1 vega": -1, "unpriced:scout held:service foundry ship-1": 1})
        some = event("h", "gain", 1, {"how": "given", "goods": [goods("gas", 1, None)]}, {"place": "foundry"})
        both = self.book([*rows, some, event("x", "buy", 2, {"goods": [goods("plate", 8)], "give": [goods("ore", 10), goods("gas", 6)]}, {"place": "foundry", "party": "vega"})])
        self.assertEqual(balances(both)["unpriced:plate held:free foundry"], 4)
        entries = self.book([*rows, event("x", "buy", 2, {"goods": [goods("plate", 8)], "give": [goods("ore", 10)]}, {"place": "foundry", "party": "vega"})])
        self.expect(entries, {"unpriced:ore in:given foundry": -4, "unpriced:ore out:sold foundry vega": 4,
                              "unpriced:plate in:bought foundry vega": -4, "unpriced:plate held:free foundry": 4})
        self.assertEqual(balances(entries)["cr asset:stock foundry plate"], 60)

    def test_a_swap_passes_the_carrying_amount_on(self):
        rows = [
            START, event("b", "buy", 1, {"plant": [{"lot": "office-1", "item": "office", "amount": "90000"}], "by": [CASH]}, {"place": "aurora"}),
            event("x", "buy", 2, {"goods": [goods("plate", 40)], "give": [{"lot": "office-1"}], "back": [{**CASH, "amount": "60000"}]}, {"place": "aurora"})]
        entries = self.book(rows)
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 70000, "cr asset:stock aurora plate": 30000})
        self.expect(entries, {"item:office in:bought aurora office-1": -1, "item:office out:sold aurora office-1": 1})
        rows[-1]["data"]["back"][0]["amount"] = "95000"
        self.expect(self.book(rows), {"cr equity:opening": -100000, "cr asset:cash treasury": 105000, "cr revenue:gain aurora office office-1": -5000})
        rows[-1]["data"]["by"] = [{"as": "grant", "party": "game"}]
        self.expect(self.book(rows), {"cr equity:opening": -100000, "cr asset:cash treasury": 105000, "cr revenue:grant aurora game": -5000})

    def test_a_swap_says_where_the_excess_goes_even_when_money_is_added(self):
        swapped = lambda back: self.book([
            START, event("b", "buy", 1, {"goods": [goods("ore", 10, 6000)], "by": [CASH]}, {"place": "aurora"}),
            event("x", "buy", 2, {"goods": [goods("plate", 3), goods("gas", 3)], "give": [goods("ore", 5)], "charges": [{"as": "fee", "amount": "50"}],
                                  "by": [{**CASH, "amount": "1000"}, {"as": "grant"}], "back": [{**CASH, "place": "aurora", "amount": str(back)}]}, {"place": "aurora"})],
            quotes=[quote("plate", 200, side="ask"), quote("gas", 100, side="ask")])
        self.expect(swapped(3950), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 93000, "cr asset:cash aurora": 3950, "cr asset:stock aurora ore": 3000, "cr asset:stock aurora plate": 33,
            "cr asset:stock aurora gas": 17})
        self.expect(swapped(3500), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 93000, "cr asset:cash aurora": 3500, "cr asset:stock aurora ore": 3000, "cr asset:stock aurora plate": 300 + 33,
            "cr asset:stock aurora gas": 150 + 17})
        self.expect(swapped(4100), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 93000, "cr asset:cash aurora": 4100, "cr asset:stock aurora ore": 3000, "cr asset:stock aurora plate": 33,
            "cr asset:stock aurora gas": 17, "cr revenue:grant aurora": -150})

    def test_goods_sold_and_bought_back_were_not_sold(self):
        rows = [
            START, event("b", "buy", 1, {"goods": [goods("ore", 10, 10000)], "by": [CASH]}, {"place": "aurora"}),
            event("s", "sell", 2, {"goods": [goods("ore", 10, 20000)], "by": [CASH]}, {"place": "aurora", "party": "vega", "purpose": "trade"}),
            event("r", "buy", 3, {"goods": [goods("ore", 10, 21000, of="s")], "by": [CASH]}, {"place": "borealis", "party": "vega"})]
        self.expect(self.book(rows), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 89000, "cr asset:stock borealis ore": 10000, "cr expense:other borealis ore vega": 1000})
        self.expect(self.book(rows), {"item:ore in:bought aurora": -10, "item:ore held:free borealis": 10})
        returned = event("r", "buy", 3, {"goods": [goods("ore", 4, 8000, of="s")], "by": [CASH]}, {"place": "aurora", "party": "vega"})
        self.expect(self.book(rows[:3] + [returned]), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 102000, "cr asset:stock aurora ore": 4000,
            "cr revenue:goods aurora ore trade vega": -12000, "cr expense:goods aurora ore trade vega": 6000})
        cheap = event("r", "buy", 3, {"goods": [goods("ore", 4, 7000, of="s")], "by": [CASH]}, {"place": "aurora", "party": "vega"})
        self.expect(self.book(rows[:3] + [cheap]), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 103000, "cr asset:stock aurora ore": 4000,
            "cr revenue:goods aurora ore trade vega": -12000, "cr expense:goods aurora ore trade vega": 6000, "cr revenue:gain aurora ore vega": -1000})

    def test_a_round_trip_is_found_without_being_named(self):
        aurora, hour = {"place": "aurora"}, 3600000
        trade = lambda name, kind, time, units, amount, party="vega", **rest: event(
            name, kind, time, {"goods": [goods("ore", units, amount)], "by": [CASH], **rest}, {**aurora, **({"party": party} if party else {})})
        stock = [START, trade("b", "buy", hour, 10, 10000, None), trade("s", "sell", 2 * hour, 10, 20000)]

        def result(*rows, **policy):
            cells = balances(self.book([*stock, *rows], **policy), {"cr"})
            names = ("revenue:goods", "expense:goods", "expense:other", "revenue:gain", "asset:stock aurora ore")
            return [sum(amount for key, amount in cells.items() if key.startswith(f"cr {name}")) for name in names]
        sold = lambda back, party="vega": [-20000, 10000, 0, 0, back]
        self.assertEqual(result(trade("r", "buy", 3 * hour, 10, 21000)), [0, 0, 1000, 0, 10000])
        self.assertEqual(result(trade("r", "buy", 3 * hour, 10, 18000)), [0, 0, 0, -2000, 10000])
        self.assertEqual(result(trade("r", "buy", 2 * hour + WEEK, 10, 21000)), [0, 0, 1000, 0, 10000])
        self.assertEqual(result(trade("r", "buy", 2 * hour + WEEK + 1, 10, 21000)), sold(21000))
        self.assertEqual(result(trade("r", "buy", 2 * hour, 10, 21000)), [0, 0, 1000, 0, 10000])
        job = event("z", "begin", 2 * hour, {"as": "job"}, {**aurora, "lot": "job-1"})
        self.assertEqual(result(job, trade("t", "buy", 2 * hour, 10, 21000, to={"lot": "job-1"})), [0, 0, 1000, 0, 10000])
        self.assertEqual(result(trade("t", "buy", 2 * hour, 10, 21000, to={"place": "aurora", "lot": "box-1"})), [0, 0, 0, 10000 - 20000, 21000])
        self.assertEqual(result(trade("r", "buy", 3 * hour, 10, 21000, "kestrel")), sold(21000))
        self.assertEqual(result(trade("r", "buy", 3 * hour, 10, 21000, None)), sold(21000))
        self.assertEqual(result(trade("r", "buy", 3 * hour, 4, 9000)), [-12000, 6000, 1000, 0, 4000])
        self.assertEqual(result(trade("r", "buy", 3 * hour, 14, 29400)), [0, 0, 1000, 0, 10000 + 8400])
        self.assertEqual(result(trade("r", "buy", 3 * hour, 14, 28000, charges=[{"as": "fee", "amount": "1400"}])), [0, 0, 1000, 0, 10000 + 8400])
        nobody = event("r", "buy", 3 * hour, {"goods": [goods("ore", 10, None)], "charges": [{"as": "fee", "amount": "100"}], "by": [CASH]}, {**aurora, "party": "vega"})
        self.assertEqual(result(nobody), sold(100))
        swapped = event("r", "buy", 4 * hour, {"goods": [goods("ore", 10)], "give": [goods("gas", 5)]}, {**aurora, "party": "vega"})
        gas = event("g", "buy", 3 * hour, {"goods": [goods("gas", 5, 700)], "by": [CASH]}, aurora)
        self.assertEqual(result(gas, swapped), [0, 0, 0, -(20000 - 700), 10000])
        self.assertEqual(result(event("g", "gain", 3 * hour, {"how": "mined", "goods": [goods("gas", 5, None)]}, aurora), swapped), sold(0))
        found = event("c", "count", 3 * hour, {"goods": [goods("ore", 4)]}, aurora)
        learned = event("r", "buy", 3 * hour, {"goods": [goods("ore", 4, 900, of="c")], "by": [CASH]}, {**aurora, "party": "vega"}, known=9 * hour)
        self.assertEqual(result(found, learned), sold(900))

    def test_the_policy_says_how_long_a_sale_can_be_undone(self):
        trade = lambda name, kind, time, amount: event(name, kind, time, {"goods": [goods("ore", 10, amount)], "by": [CASH]}, {"place": "aurora", "party": "vega" if time > 1 else "kestrel"})
        rows = lambda days: [START, trade("b", "buy", 1, 10000), trade("s", "sell", 2, 20000), trade("r", "buy", 2 + days * WEEK // 7, 21000)]
        self.with_limits()
        left = lambda days, idle: balances(self.book(rows(days), limits=self.idle(idle)), {"cr"}).get("cr revenue:goods aurora ore vega", 0)
        self.assertEqual([left(9, 8), left(9, 9), left(9, None), left(7, None), left(7, 1)], [-20000, 0, -20000, 0, 0])

    def test_a_trade_without_a_name_does_not_come_back(self):
        for party in ({}, {"party": "unknown"}):
            trade = lambda name, kind, time, amount, **of: event(name, kind, time, {"goods": [goods("ore", 10, amount, **of)], "by": [CASH]}, {"place": "aurora", **party})
            with self.subTest(party=party):
                name, rows = " ".join(["aurora ore", *party.values()]), [START, trade("b", "buy", 1, 10000), trade("s", "sell", 2, 20000)]
                self.expect(self.book([*rows, trade("r", "buy", 3, 21000)]), {
                    "cr equity:opening": -100000, "cr asset:cash treasury": 100000 - 10000 + 20000 - 21000, "cr asset:stock aurora ore": 21000,
                    f"cr revenue:goods {name}": -20000, f"cr expense:goods {name}": 10000})
                self.refuse([*rows, trade("r", "buy", 3, 21000, of="s")], "r: s does not name who took the ore. Write this without of")

    def test_the_oldest_sale_comes_back_first(self):
        trade = lambda name, kind, time, units, amount, party="vega", **rest: event(name, kind, time, {"goods": [goods("ore", units, amount)], "by": [CASH]}, {"place": "aurora", "party": party}, **rest)
        rows = [START, trade("b", "buy", 1, 10, 1000, "kestrel"), trade("s1", "sell", 2, 3, 600), trade("s2", "sell", 3, 3, 900), trade("r", "buy", 4, 4, 1000)]
        entries = self.book(rows)
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 100000 - 1000 + 1500 - 1000, "cr asset:stock aurora ore": 800,
            "cr revenue:goods aurora ore vega": -(900 - 300), "cr expense:goods aurora ore vega": 200, "cr expense:other aurora ore vega": 1000 - 600 - 300})
        self.expect(entries, {"item:ore in:bought aurora kestrel": -10, "item:ore out:sold aurora vega": 2, "item:ore held:free aurora": 8})
        both = self.book([*rows, trade("late", "sell", 2, 1, 250, known=9)])
        self.assertEqual([entry["id"] for entry in both][4:], ["s1/r2", "s2/r2", "r", "late", "s2/r3", "r/r2"])
        self.expect(both, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99500 + 250, "cr asset:stock aurora ore": 700,
            "cr revenue:goods aurora ore vega": -900, "cr expense:goods aurora ore vega": 300, "cr expense:other aurora ore vega": 1000 - 600 - 250})
        never = self.book([*rows, event("no", "void", 2, {}, known=9, revision=2, corrects="s1")])
        self.assertEqual([entry["id"] for entry in never][7:], ["no", "s2/r3", "r/r2"])
        self.expect(never, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 100000 - 1000 + 900 - 1000, "cr asset:stock aurora ore": 1000 + 250,
            "cr revenue:gain aurora ore vega": -(900 - 750)})

    def test_a_sale_comes_back_through_a_go_between(self):
        ties = lambda **kinds: {"parties": [{"id": party, "kind": kind} for party, kind in kinds.items()]}
        trade = lambda name, kind, time, amount, party=None, **more: event(name, kind, time, {"goods": [goods("water", 10, amount, **more)], "by": [CASH]}, {"place": "aurora", **({"party": party} if party else {})})
        start = [START, trade("b", "buy", 1, 10000), trade("s", "sell", 2, 20000, "vega")]
        back, cash = trade("r", "buy", 3, 21000, "kestrel", of="s"), 100000 - 10000 + 20000 - 21000
        friends = ties(vega="related", kestrel="related")
        self.expect(self.book([*start, back], **friends), {"cr equity:opening": -100000, "cr asset:cash treasury": cash, "cr asset:stock aurora water": 10000, "cr expense:other aurora water kestrel": 1000})
        self.expect(self.book([*start, trade("r", "buy", 3, 21000, "kestrel")], **friends), {
            "cr equity:opening": -100000, "cr asset:cash treasury": cash, "cr asset:stock aurora water": 21000, "cr revenue:goods aurora water vega": -20000, "cr expense:goods aurora water vega": 10000})
        for kinds in ({"vega": "independent", "kestrel": "related"}, {"vega": "related", "kestrel": "independent"}, {"vega": "independent", "kestrel": "independent"}, {"vega": "related"}, {}):
            with self.subTest(kinds=kinds):
                self.refuse([*start, back], "r", "s went to vega, not to kestrel", **ties(**kinds))
        first, later = self.raw([*start, back], **friends), event("f", "spend", 9, {"by": [{**CASH, "amount": "5"}], "into": [{"as": "fee"}]})
        self.assertEqual(self.raw([*start, back, later], prior=first, **ties(vega="related", kestrel="independent")), self.raw([*start, back, later], prior=first, **friends))

    def test_of_two_sales_of_one_moment_the_name_says_which_comes_back(self):
        trade = lambda name, kind, time, amount, place, **at: event(name, kind, time, {"goods": [goods("water", 10, amount)], "by": [CASH]}, {"place": place, **at})
        entries = self.book([
            START, trade("o", "buy", 1, 10000, "borealis"), trade("z", "buy", 2, 5000, "aurora"),
            trade("b", "sell", 2, 30000, "borealis", party="vega"), trade("a", "sell", 2, 20000, "aurora", party="vega"), trade("r", "buy", 3, 24000, "aurora", party="vega")])
        self.assertEqual([entry["id"] for entry in entries][-5:], ["b", "z", "a", "a/r2", "r"])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 100000 - 10000 - 5000 + 20000 + 30000 - 24000, "cr asset:stock aurora water": 5000,
            "cr revenue:goods borealis water vega": -30000, "cr expense:goods borealis water vega": 10000, "cr expense:other aurora water vega": 24000 - 20000})

    def test_goods_bought_back_are_as_unknown_as_before(self):
        entries = self.book([
            START, event("b", "buy", 1, {"goods": [goods("ore", 6, 60)], "by": [CASH]}, {"place": "aurora"}),
            event("m", "gain", 1, {"how": "mined", "goods": [goods("ore", 4, None)]}, {"place": "aurora"}),
            event("s", "sell", 2, {"goods": [goods("ore", 5, 50)], "by": [CASH]}, {"place": "aurora", "party": "vega"}),
            event("r", "buy", 3, {"goods": [goods("ore", 5, 50, of="s")], "by": [CASH]}, {"place": "aurora", "party": "vega"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99940, "cr asset:stock aurora ore": 60, "item:ore in:bought aurora": -6,
            "item:ore in:mined aurora": -4, "item:ore held:free aurora": 10, "unpriced:ore in:mined aurora": -4, "unpriced:ore held:free aurora": 4})

    def test_a_trip_that_brings_nothing_is_a_cost_by_kind(self):
        rows = [
            START, event("b", "buy", 1, {"goods": [goods("fuel", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
            event("r", "begin", 2, {"as": "run"}, {"lot": "trip-1", "place": "aurora", "purpose": "search"}),
            event("f", "use", 3, {"goods": [goods("fuel", 9)], "from": {"place": "aurora"}, "into": [{"to": "trip-1", "as": "fuel"}]}),
            event("l", "spend", 3, {"by": [{**CASH, "amount": "300"}], "into": [{"to": "trip-1", "as": "supplies"}]})]
        entries = self.book(rows + [event("c", "close", 4, {"into": [{"as": "kind"}]}, {"lot": "trip-1"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 98700, "cr asset:stock aurora fuel": 100,
            "cr expense:fuel aurora trip-1 search": 900, "cr expense:supplies aurora trip-1 search": 300})
        paid = event("e", "earn", 4, {"services": [{"as": "mission"}], "by": [{**CASH, "amount": "20000"}]}, {"lot": "trip-1"})
        found = event("y", "yield", 4, {"goods": [goods("ore", 6)], "into": [{"as": "kind", "weight": "20000"}], "final": True,
                                        "to": {"place": "aurora"}}, {"lot": "trip-1"})
        entries = self.book(rows + [paid, found], quotes=[quote("ore", 500)])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 118700, "cr asset:stock aurora fuel": 100, "cr asset:stock aurora ore": 157,
            "cr expense:fuel aurora trip-1 search": 782, "cr expense:supplies aurora trip-1 search": 261,
            "cr revenue:service:mission aurora trip-1 search": -20000})

    def test_a_trip_paid_by_a_mission_brings_goods_without_a_price(self):
        rows = [
            START, event("r", "begin", 2, {"as": "run"}, {"lot": "trip-1", "place": "aurora", "purpose": "search"}),
            event("l", "spend", 3, {"by": [{**CASH, "amount": "300"}], "into": [{"to": "trip-1", "as": "supplies"}]}),
            event("y", "yield", 4, {"goods": [goods("ore", 6, None)], "into": [{"as": "kind"}], "final": True, "to": {"place": "aurora"}}, {"lot": "trip-1"})]
        self.expect(self.book(rows), {"cr equity:opening": -100000, "cr asset:cash treasury": 99700, "cr expense:supplies aurora trip-1 search": 300})
        self.expect(self.book(rows), {
            "item:ore held:free aurora": 6, "item:ore in:mined aurora trip-1 search": -6,
            "unpriced:ore held:free aurora": 6, "unpriced:ore in:mined aurora trip-1 search": -6})

    def test_a_permit_and_a_policy_are_used_up_day_by_day(self):
        rows = [
            START,
            event("p", "begin", 1, {"as": "right", "cash": [{"place": "treasury", "amount": "6000"}], "life": {"in": "days", "units": "30"}},
                  {"lot": "permit-1", "place": "aurora", "party": "guild", "purpose": "trade"}),
            event("i", "begin", 1, {"as": "prepaid", "life": {"in": "days", "units": "7"}}, {"lot": "policy-1", "party": "insurer"}),
            event("j", "spend", 1, {"by": [{"as": "payable", "lot": "bill-1", "party": "insurer", "amount": "1000"}]}, {"lot": "policy-1"}),
            event("r", "begin", 2, {"as": "run"}, {"lot": "run-1", "place": "quarry", "purpose": "ore"}),
            event("w", "wear", 11, {"units": "10", "into": [{"as": "upkeep"}]}, {"lot": "permit-1"}),
            event("v", "wear", 11, {"units": "3", "into": [{"to": "run-1", "as": "premium"}]}, {"lot": "policy-1"})]
        entries = self.book(rows)
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 94000, "cr asset:right permit-1 guild": 4000, "cr expense:upkeep aurora permit-1 trade guild": 2000,
            "cr liability:payable bill-1 insurer": -1000, "cr asset:advance policy-1 insurer": 571, "cr asset:wip:premium quarry run-1": 429})
        self.expect(entries, {"life:days memo:life permit-1": 20, "life:days memo:contra permit-1": -20, "life:days memo:life policy-1": 4,
                              "life:days memo:contra policy-1": -4}, "life:days")
        self.expect(entries, {"count memo:open:run quarry run-1 ore": 1, "count memo:contra run-1": -1}, "count")
        ended = self.book(rows + [
            event("x", "wear", 12, {"units": "2", "into": [{"as": "premium"}]}, {"lot": "policy-1"}),
            event("y", "collect", 13, {"from": [{"as": "advance", "lot": "policy-1", "amount": "286"}], "to": [CASH]}),
            event("z", "close", 13, {}, {"lot": "policy-1"}),
            event("t", "close", 13, {"into": [{"as": "other"}]}, {"lot": "permit-1"})])
        self.expect(ended, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 94286, "cr expense:upkeep aurora permit-1 trade guild": 2000,
            "cr liability:payable bill-1 insurer": -1000, "cr expense:premium policy-1 insurer": 285, "cr asset:wip:premium quarry run-1": 429,
            "cr expense:other aurora permit-1 trade guild": 4000})
        self.expect(ended, {}, "life:days")

    def test_goods_can_be_pay(self):
        entries = self.book([
            START, event("b", "buy", 1, {"goods": [goods("plate", 10, 500)], "by": [CASH]}, {"place": "aurora"}),
            event("o", "begin", 2, {"as": "contract", "goods": [goods("plate", 4)], "cash": [{"place": "treasury", "amount": "900"}], "from": {"place": "aurora"}},
                  {"lot": "mission-1", "place": "aurora", "purpose": "scout"}),
            event("d", "use", 3, {"goods": [goods("plate", 4)], "from": {"lot": "mission-1"}, "into": [{"as": "labor"}]}, {"lot": "mission-1", "party": "pilot-9"}),
            event("e", "spend", 3, {"by": [{"as": "escrow", "lot": "mission-1", "amount": "900"}], "into": [{"as": "labor"}]}, {"lot": "mission-1", "party": "pilot-9"}),
            event("c", "close", 3, {}, {"lot": "mission-1"})])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 98600, "cr asset:stock aurora plate": 300,
                              "cr expense:labor aurora plate mission-1 scout pilot-9": 200, "cr expense:labor aurora mission-1 scout pilot-9": 900})
        self.expect(entries, {"item:plate in:bought aurora": -10, "item:plate held:free aurora": 6, "item:plate out:given aurora mission-1 scout pilot-9": 4})

    def test_a_job_shows_what_waits_what_runs_and_what_is_done(self):
        rows = [
            START, event("b", "buy", 1, {"goods": [goods("ore", 30, 3000)], "by": [CASH]}, {"place": "foundry"}),
            event("o", "begin", 2, {"as": "job", "goods": [goods("ore", 30)], "from": {"place": "foundry"}}, {"lot": "job-1", "place": "foundry"}),
            event("r", "use", 3, {"goods": [goods("ore", 20)], "from": {"lot": "job-1"}}, {"lot": "job-1"})]
        ore = lambda extra: {key: value for key, value in balances(self.book(rows + extra), ["item:ore"]).items() if "bought" not in key}
        self.assertEqual(ore([]), {"item:ore held:reserved foundry job-1": 10, "item:ore held:job foundry job-1": 20})
        half = event("y", "yield", 4, {"goods": [goods("plate", 1)], "left": "3"}, {"lot": "job-1"})
        self.assertEqual(ore([half]), {"item:ore held:reserved foundry job-1": 10, "item:ore held:job foundry job-1": 15, "item:ore out:spent foundry job-1": 5})
        self.assertEqual(balances(self.book(rows + [half]), ["cr"]), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 97000, "cr asset:stock foundry ore": 1000, "cr asset:wip foundry job-1": 1500,
            "cr asset:stock foundry plate": 500})
        stop = event("z", "close", 5, {"to": {"place": "foundry"}, "into": [{"as": "waste"}]}, {"lot": "job-1"})
        self.assertEqual(ore([half, stop]), {"item:ore held:free foundry": 10, "item:ore out:spent foundry job-1": 5, "item:ore out:lost foundry job-1": 15})
        self.assertEqual(balances(self.book(rows + [half, stop]))["cr expense:waste foundry job-1"], 1500)

    def test_a_job_is_written_down_like_its_product(self):
        at, inside = {"place": "foundry"}, {"lot": "job-1"}
        rows = [START, event("b", "buy", 1, {"goods": [goods("ore", 25, 5000)], "by": [CASH]}, at),
                event("o", "begin", 2, {"as": "job", "goods": [goods("ore", 25)], "from": at}, {**inside, **at, "purpose": "plates"}),
                event("u", "use", 3, {"goods": [goods("ore", 25)], "from": inside}, inside), event("f", "spend", 3, {"by": [{**CASH, "amount": "2000"}], "into": [{"as": "fee"} | {"to": "job-1"}]}),
                event("d", "impair", 4, {"plant": [{"lot": "job-1", "item": "plate", "amount": "1500"}], "cause": "price"}),
                event("l", "spend", 5, {"by": [{**CASH, "amount": "500"}], "into": [{"to": "job-1"}]}),
                event("y", "yield", 6, {"goods": [goods("plate", 10)], "final": True}, inside)]
        entries = self.book(rows)
        self.assertEqual([(move["amount"], move["from"]["account"], move["basis"]) for entry in entries if entry["id"] == "d" for move in entry["moves"]],
                         [("1071", "asset:wip", "estimated"), ("429", "asset:wip:fee", "estimated")])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 92500, "cr expense:impairment:price foundry plate job-1 plates": 1500, "cr asset:stock foundry plate": 6000})
        self.refuse([*rows[:5], event("x", "impair", 4, {"plant": [{"lot": "job-1", "amount": "7001"}]})], "x: Only 7000 is left to impair")

    def test_support_forgiveness_and_what_a_leaver_takes(self):
        entries = self.book([
            START,
            event("e", "earn", 1, {"services": [{"as": "freight", "amount": "800"}, {"as": "support", "party": "reserve", "amount": "40"}], "by": [CASH]},
                  {"party": "vega"}),
            event("r", "spend", 2, {"by": [{"as": "payable", "lot": "rent-1", "amount": "500"}], "into": [{"as": "upkeep"}]}, {"party": "station"}),
            event("f", "apply", 3, {"from": [{"as": "gain"}], "to": [{"as": "payable", "lot": "rent-1", "amount": "200"}]}, {"party": "station"}),
            event("b", "buy", 4, {"plant": [{"lot": "ship-3", "item": "scout", "amount": "8000"}], "goods": [goods("fuel", 5, 50)], "by": [CASH]}, {"place": "aurora"}),
            event("l", "close", 5, {"into": [{"as": "distributed"}]}, {"lot": "ship-3", "party": "pilot-3"}),
            event("m", "pay", 5, {"from": [CASH], "to": [{"as": "distributed", "amount": "1200"}]}, {"party": "pilot-3"}),
            event("g", "use", 5, {"goods": [goods("fuel", 2)], "into": [{"as": "distributed"}]}, {"place": "aurora", "party": "pilot-3"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 100000 + 840 - 8050 - 1200, "cr revenue:service:freight vega": -800,
            "cr revenue:support reserve": -40, "cr expense:upkeep station": 500, "cr liability:payable rent-1 station": -300,
            "cr revenue:gain station": -200, "cr equity:distributed pilot-3": 8000 + 1200 + 20, "cr asset:stock aurora fuel": 30})
        self.expect(entries, {"item:scout in:bought aurora ship-3": -1, "item:scout out:given aurora ship-3 pilot-3": 1,
                              "item:fuel in:bought aurora": -5, "item:fuel held:free aurora": 3, "item:fuel out:given aurora pilot-3": 2})

    def test_goods_from_an_own_wreck_return_at_what_was_lost(self):
        rows = [
            START, event("b", "buy", 1, {"goods": [goods("crate", 10, 3000)], "by": [CASH]}, {"place": "aurora"}),
            event("l", "lose", 2, {"cause": "raid", "goods": [goods("crate", 10)]}, {"place": "aurora", "actor": "pilot-2"}),
            event("r", "gain", 3, {"how": "recovered", "goods": [goods("crate", 4, of="l")]}, {"place": "borealis", "actor": "pilot-1"})]
        entries = self.book(rows)
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 97000, "cr expense:loss:raid aurora crate pilot-2": 3000,
            "cr asset:stock borealis crate": 1200, "cr revenue:recovery borealis crate pilot-1": -1200})
        self.expect(entries, {"item:crate in:bought aurora": -10, "item:crate out:lost aurora pilot-2": 10,
                              "item:crate in:salvaged borealis pilot-1": -4, "item:crate held:free borealis": 4})
        rest = event("t", "gain", 4, {"how": "recovered", "goods": [goods("crate", 6, of="l")]}, {"place": "borealis"})
        self.assertEqual(balances(self.book(rows + [rest]))["cr asset:stock borealis crate"], 3000)

    def test_loss_and_recovery_stay_apart(self):
        base = [
            START,
            event("b", "buy", 1, {"goods": [goods("plate", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
            event("l", "lose", 2, {"cause": "piracy", "goods": [goods("plate", 4)], "cash": [{"place": "treasury", "amount": "50"}]},
                  {"place": "aurora", "purpose": "haul"}),
            event("k", "begin", 3, {"as": "claim", "claimed": "400", "dueMs": "90"}, {"lot": "claim-1", "party": "insurer", "purpose": "haul"})]
        entries = self.book(base)
        self.expect(entries, {"clock memo:due claim-1 insurer": 90, "clock memo:contra claim-1": -90}, "clock")
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 98950, "cr asset:stock aurora plate": 600,
            "cr expense:loss:piracy aurora plate haul": 400, "cr expense:loss:piracy treasury haul": 50,
            "cr memo:claimed claim-1 haul insurer": 400, "cr memo:contra claim-1": -400})
        agreed = event("g", "apply", 4, {"from": [{"as": "recovery"}], "to": [{"as": "receivable", "amount": "300"}]}, {"lot": "claim-1"})
        paid = event("p", "collect", 5, {"from": [{"as": "receivable"}], "to": [{**CASH, "amount": "300"}]}, {"lot": "claim-1"})
        done = event("c", "close", 6, {}, {"lot": "claim-1"})
        entries = self.book(base + [agreed, paid])
        self.assertEqual(balances(entries)["cr memo:claimed claim-1 haul insurer"], 100)
        entries = self.book(base + [agreed, paid, done])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99250, "cr asset:stock aurora plate": 600,
            "cr expense:loss:piracy aurora plate haul": 400, "cr expense:loss:piracy treasury haul": 50,
            "cr revenue:recovery claim-1 haul insurer": -300})
        refused = self.book(base + [done])
        self.expect(refused, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 98950, "cr asset:stock aurora plate": 600,
            "cr expense:loss:piracy aurora plate haul": 400, "cr expense:loss:piracy treasury haul": 50})
        self.expect(refused, {}, "clock")

    def test_owners_lenders_and_the_tax_office(self):
        at = {"party": "pilot-9"}
        entries = self.book([
            event("a", "collect", 1, {"from": [{"as": "contributed"}], "to": [{**CASH, "amount": "1000"}]}, at),
            event("b", "collect", 2, {"from": [{"as": "borrowed", "lot": "loan-1"}], "to": [{**CASH, "amount": "500"}]}, {"party": "bank"}),
            event("c", "spend", 3, {"by": [{"as": "interest", "lot": "loan-1", "amount": "20"}], "into": [{"as": "interest"}]}, {"party": "bank"}),
            event("d", "pay", 4, {"from": [CASH], "to": [{"as": "interest", "lot": "loan-1", "amount": "20"}, {"as": "borrowed", "lot": "loan-1", "amount": "200"}]},
                  {"party": "bank"}),
            event("e", "apply", 5, {"from": [{"as": "declared", "lot": "div-1"}], "to": [{"as": "distributed", "amount": "90"}]}, {"party": "pilot-8"}),
            event("f", "pay", 6, {"from": [CASH], "to": [{"as": "declared", "lot": "div-1", "amount": "40"}]}, {"party": "pilot-8"}),
            event("g", "collect", 7, {"from": [{"as": "grant"}], "to": [{**CASH, "amount": "70"}]}, {"party": "league"}),
            event("h", "collect", 8, {"from": [{"as": "deposit", "lot": "berth-3"}], "to": [{**CASH, "amount": "30"}]}, {"party": "guest-1"}),
            event("i", "pay", 9, {"from": [CASH], "to": [{"as": "lent", "lot": "note-1", "amount": "100"}]}, {"party": "vega"}),
            event("j", "earn", 10, {"services": [{"as": "interest"}], "by": [{"as": "receivable", "lot": "note-1", "amount": "5"}]}, {"party": "vega"}),
            event("k", "impair", 11, {"claims": [{"as": "lent", "lot": "note-1", "amount": "60"}]}, {"party": "vega"}),
            event("l", "apply", 12, {"from": [{"as": "lent", "lot": "note-1", "amount": "60"}], "to": [{"as": "allowance", "lot": "note-1"}]}, {"party": "vega"}),
            event("m", "pay", 13, {"from": [CASH], "to": [{"as": "advance:tax", "lot": "tax-1", "amount": "50"}]}, {"party": "empire"}),
            event("n", "spend", 14, {"by": [{"as": "tax", "lot": "tax-1", "amount": "35"}], "into": [{"as": "tax"}]}, {"party": "empire"}),
            event("o", "apply", 15, {"from": [{"as": "advance:tax", "lot": "tax-1", "amount": "35"}], "to": [{"as": "tax", "lot": "tax-1"}]}, {"party": "empire"}),
            event("p", "collect", 16, {"from": [{"as": "advance:tax", "lot": "tax-1"}], "to": [{**CASH, "amount": "15"}]}, {"party": "empire"})])
        self.expect(entries, {
            "cr asset:cash treasury": 1000 + 500 - 220 - 40 + 70 + 30 - 100 - 50 + 15, "cr equity:contributed pilot-9": -1000,
            "cr liability:borrowed loan-1 bank": -300, "cr expense:interest bank": 20, "cr liability:declared div-1 pilot-8": -50,
            "cr equity:distributed pilot-8": 90, "cr revenue:grant league": -70, "cr liability:deposit berth-3 guest-1": -30,
            "cr asset:lent note-1 vega": 40, "cr asset:receivable note-1 vega": 5, "cr revenue:interest vega": -5,
            "cr expense:credit note-1 vega": 60, "cr expense:tax empire": 35})

    def test_time_tokens_results_and_free_moves(self):
        at = {"actor": "pilot-1", "purpose": "guest-water", "place": "aurora"}
        entries = self.book([
            event("w", "work", 1, {"time": [{"as": "work", "amount": "50"}, {"as": "travel", "amount": "20", "purpose": "haul"}, {"as": "idle", "amount": "30"}],
                                   "spent": [{"unit": "tokens", "amount": "2000"}, {"unit": "micro_usd", "amount": "3200"}],
                                   "imputed": [{"unit": "cr", "amount": "230"}]}, at),
            event("r", "achieve", 2, {"results": [{"metric": "guests", "amount": "4"}]}, at),
            event("s", "achieve", 3, {"results": [{"metric": "guests", "amount": "1"}]}, at, evidence=False),
            event("t", "achieve", 3, {"results": [{"metric": "guests", "amount": "2"}], "basis": "asserted"}, at),
            event("p", "post", 4, {"moves": [{"unit": "share:common", "amount": "10", "from": {"account": "holder:outstanding", "lot": "common"},
                                              "to": {"account": "holder:register", "lot": "common", "party": "pilot-9"}}]})])
        self.expect(entries, {
            "ms time:available pilot-1": -100, "ms time:work aurora guest-water pilot-1": 50, "ms time:travel aurora haul pilot-1": 20,
            "ms time:idle aurora guest-water pilot-1": 30, "tokens operator:budget guest-water": -2000,
            "tokens operator:spent guest-water pilot-1": 2000, "micro_usd operator:budget guest-water": -3200,
            "micro_usd operator:spent guest-water pilot-1": 3200, "cr operator:budget guest-water": -230,
            "cr operator:imputed guest-water pilot-1": 230, "metric:guests outcome:measured": -7,
            "metric:guests outcome:achieved aurora guest-water pilot-1": 4, "metric:guests outcome:claimed aurora guest-water pilot-1": 1 + 2,
            "share:common holder:outstanding common": -10, "share:common holder:register common pilot-9": 10})

    def test_contract_commitments_fall_as_work_is_billed(self):
        entries = self.book([
            START,
            event("o", "begin", 1, {"as": "contract", "committed": "6200", "dueMs": "500"}, {"lot": "po-7", "party": "vega", "purpose": "design"}),
            event("s", "spend", 2, {"by": [{"as": "payable", "amount": "900"}, {"as": "payable:retained", "amount": "100"}], "into": [{"as": "other"}]}, {"lot": "po-7"}),
            event("a", "amend", 3, {"committed": "4000"}, {"lot": "po-7"}),
            event("r", "apply", 4, {"from": [{"as": "payable"}], "to": [{"as": "payable:retained", "amount": "100"}]}, {"lot": "po-7"}),
            event("q", "begin", 5, {"as": "contract", "promised": "9000"}, {"lot": "so-1", "party": "vega", "purpose": "water"}),
            event("e", "earn", 6, {"services": [{"as": "water"}], "by": [{"as": "receivable", "amount": "2500"}]}, {"lot": "so-1"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 100000, "cr liability:payable po-7 vega": -1000,
            "cr expense:other po-7 design vega": 1000, "cr memo:committed po-7 design vega": 4000, "cr memo:contra po-7": -4000,
            "cr memo:promised so-1 water vega": 6500, "cr memo:contra so-1": -6500, "cr asset:receivable so-1 vega": 2500,
            "cr revenue:service:water so-1 water vega": -2500})


class MinimumCases(Case):
    def test_1_own_storage_value_changes_nothing(self):
        quote = {"item": "water", "place": "aurora", "side": "bid", "price": "1400", "depth": "10", "atMs": "5"}
        rows = [START, event("b", "buy", 1, {"goods": [goods("water", 10, 10000)], "by": [CASH]}, {"place": "aurora"})]
        plain, quoted = self.raw(rows), self.raw(rows, quotes=[quote])
        self.assertEqual(plain, quoted)
        self.expect(self.book(rows), {"cr equity:opening": -100000, "cr asset:cash treasury": 90000, "cr asset:stock aurora water": 10000})

    def test_2_sale_with_a_fee(self):
        entries = self.book([
            START, event("b", "buy", 1, {"goods": [goods("water", 10, 10000)], "by": [CASH]}, {"place": "aurora"}),
            event("s", "sell", 2, {"goods": [goods("water", 4, 6000)], "charges": [{"as": "fee", "amount": "200"}], "by": [CASH]}, {"place": "aurora"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 90000 + 5800, "cr revenue:goods aurora water": -6000,
            "cr expense:goods aurora water": 4000, "cr expense:fee aurora": 200, "cr asset:stock aurora water": 6000})
        self.assertEqual(6000 - 4000 - 200, 1800)

    def test_3_one_bid_fills_once_across_two_sites(self):
        rows = [START] + [event(f"b{i}", "buy", 1, {"goods": [goods("ore", 10, 100)], "by": [CASH]}, {"place": place})
                          for i, place in enumerate(["aurora", "borealis"])]
        rows.append(event("s", "sell", 2, {"goods": [goods("ore", 10, 2000)], "by": [CASH]}, {"place": "aurora", "party": "vega"}))
        entries = self.book(rows)
        self.expect(entries, {"item:ore in:bought aurora": -10, "item:ore in:bought borealis": -10, "item:ore held:free borealis": 10,
                              "item:ore out:sold aurora vega": 10})
        self.assertEqual(sum(-v for k, v in balances(entries).items() if k.startswith("cr revenue")), 2000)

    def test_4_unexplained_rise_and_fall_stay_two_open_items(self):
        entries = self.book([START, event("up", "gap", 1, {"how": "found", "cash": [{"place": "treasury", "amount": "10000"}]}),
                             event("down", "gap", 2, {"how": "missing", "cash": [{"place": "treasury", "amount": "10000"}]})])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 100000})
        self.assertEqual(open_items(entries), {"up:0": ("found", 10000), "down:0": ("missing", 10000)})

    def test_5_a_package_is_owned_once(self):
        shipper = self.book([
            START, event("b", "buy", 1, {"goods": [goods("glass", 5, 6000)], "by": [CASH]}, {"place": "aurora"}),
            event("p", "begin", 2, {"as": "parcel", "goods": [goods("glass", 5)], "from": {"place": "aurora"}, "cash": [{"place": "treasury", "amount": "800"}]},
                  {"lot": "crate-9", "party": "kestrel"})])
        self.expect(shipper, {"cr equity:opening": -100000, "cr asset:cash treasury": 93200, "cr asset:restricted crate-9 kestrel": 800,
                              "cr asset:stock glass crate-9": 6000})
        self.expect(shipper, {"item:glass in:bought aurora": -5, "item:glass held:away crate-9 kestrel": 5})
        carrier = [event("c", "begin", 2, {"as": "custody", "goods": [goods("glass", 5)], "exposed": "9000"},
                         {"lot": "crate-9", "place": "hold:kestrel-1", "party": "lantern"})]
        self.expect(self.book(carrier), {
            "item:glass held:custody hold:kestrel-1 crate-9 lantern": 5, "item:glass custody:owner hold:kestrel-1 crate-9 lantern": -5,
            "cr memo:exposed crate-9 lantern": 9000, "cr memo:contra crate-9": -9000})
        done = self.book(carrier + [event("d", "close", 3, {}, {"lot": "crate-9"}),
                                    event("f", "earn", 3, {"services": [{"as": "freight"}], "by": [{**CASH, "amount": "800"}]}, {"party": "lantern"})])
        self.expect(done, {"cr asset:cash treasury": 800, "cr revenue:service:freight lantern": -800}, "cr", "item:glass", "count")

    def test_6_a_late_receipt_restates_once(self):
        first = event("p", "spend", 10, {"by": [{**CASH, "amount": "300"}], "into": [{"as": "other"}]}, {"purpose": "haul"}, evidence=False)
        late = event("p2", "spend", 10, {"by": [{**CASH, "amount": "300"}], "into": [{"as": "fuel"}]}, {"purpose": "haul"}, known=90, revision=2, corrects="p")
        issued = self.raw([START, first])
        entries = self.book([START, first, late, late])
        self.assertEqual(lines(entries[:2]).replace(" ", ""), issued)
        self.assertEqual([(e["id"], e["revision"], e["corrects"], e["effectiveMs"], e["admittedMs"]) for e in entries],
                         [("start", 1, None, "0", "0"), ("p", 1, None, "10", "10"), ("p2", 2, "p", "10", "90")])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99700, "cr expense:fuel haul": 300})

    def test_7_an_open_job_keeps_its_goods_and_its_keeper(self):
        entries = self.book([
            START, event("b", "buy", 1, {"goods": [goods("ore", 4, 400)], "by": [CASH]}, {"place": "foundry"}),
            event("o", "begin", 2, {"as": "job", "goods": [goods("ore", 4)], "from": {"place": "foundry"}},
                  {"lot": "job-1", "place": "foundry", "purpose": "plates", "actor": "pilot-1", "party": "steward"})])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99600, "cr asset:stock foundry ore": 400})
        self.expect(entries, {"item:ore in:bought foundry": -4, "item:ore held:reserved foundry job-1": 4, "count memo:contra job-1": -1,
                              "count memo:open:job foundry job-1 plates steward": 1})

    def test_8_a_quote_never_changes_what_was_earned(self):
        rows = [START, event("b", "buy", 1, {"goods": [goods("water", 10, 10000)], "by": [CASH]}, {"place": "aurora"}),
                event("s", "earn", 2, {"services": [{"as": "guest"}], "by": [{**CASH, "amount": "5200"}]}, {"place": "aurora"}),
                event("u", "use", 2, {"goods": [goods("water", 4)], "into": [{"as": "supplies"}]}, {"place": "aurora"})]
        self.assertEqual(sum(v for k, v in balances(self.book(rows)).items() if "revenue" in k or "expense" in k), -1200)
        quote = {"item": "water", "place": "aurora", "side": "ask", "price": "1400", "depth": "4", "atMs": "5"}
        self.assertEqual(self.raw(rows), self.raw(rows, quotes=[quote]))

    def test_9_one_hauler_serves_one_trip_at_a_time(self):
        rows = [START, event("b", "buy", 1, {"goods": [goods("ore", 10, 1000)], "by": [CASH]}, {"place": "quarry"})]
        rows += [event(f"r{i}", "begin", 2, {"as": "run", "goods": [goods("ore", 10)], "from": {"place": "quarry"}}, {"lot": f"run-{i}"}) for i in (1, 2)]
        entries = self.book(rows)
        self.assertEqual(balances(entries)["item:ore in:found quarry"], -10)
        self.assertEqual(balances(entries)["unpriced:ore held:transit run-2"], 10)
        self.assertEqual(balances(entries)["cr asset:stock ore run-1"], 1000)

    def test_10_a_tank_nobody_could_count_is_unknown(self):
        entries = self.book([
            START, event("b", "buy", 1, {"goods": [goods("oxygen", 8, 80)], "by": [CASH]}, {"place": "aurora"}),
            event("c", "count", 2, {"goods": [goods("oxygen", None)]}, {"place": "aurora"})])
        self.expect(entries, {"item:oxygen in:bought aurora": -8, "item:oxygen held:free aurora": 8, "count memo:unknown aurora oxygen": 1,
                              "count memo:contra": -1})

    def test_freight_with_an_outside_buyer(self):
        entries = self.book([
            START, event("b", "gain", 1, {"how": "contributed", "goods": [goods("lot", 1, 6000)]}, {"place": "aurora"}),
            event("p", "begin", 2, {"as": "parcel", "goods": [goods("lot", 1)], "from": {"place": "aurora"}, "cash": [{"place": "treasury", "amount": "800"}]},
                  {"lot": "crate-1", "party": "kestrel"}),
            event("s", "sell", 3, {"goods": [goods("lot", 1, 9000)], "from": {"lot": "crate-1"}, "by": [{"as": "receivable", "lot": "inv-1", "party": "vega"}]}, {"party": "vega"}),
            event("f", "spend", 3, {"by": [{"as": "escrow", "amount": "800"}], "into": [{"as": "freight"}]}, {"lot": "crate-1"}),
            event("e", "close", 3, {}, {"lot": "crate-1"}),
            event("c", "collect", 4, {"from": [{"as": "receivable", "lot": "inv-1"}], "to": [{**CASH, "amount": "9000"}]}, {"party": "vega"})])
        cells = balances(entries)
        self.assertEqual(sum(v for k, v in cells.items() if k.startswith(("cr revenue:goods", "cr expense"))), -2200)
        self.assertEqual(cells["cr asset:cash treasury"], 100000 - 800 + 9000)
        self.assertFalse([k for k in cells if "crate-1" in k and k.startswith(("cr asset", "count", "item:lot held"))])

    def test_freight_inside_one_group(self):
        entries = self.book([
            START, event("b", "gain", 1, {"how": "contributed", "goods": [goods("lot", 1, 6000)]}, {"place": "aurora"}),
            event("p", "begin", 2, {"as": "parcel", "goods": [goods("lot", 1)], "from": {"place": "aurora"}, "cash": [{"place": "treasury", "amount": "800"}]},
                  {"lot": "crate-1", "party": "kestrel"}),
            event("f", "spend", 3, {"by": [{"as": "escrow", "amount": "800"}]}, {"lot": "crate-1"}),
            event("y", "yield", 3, {"goods": [goods("lot", 1)], "final": True, "to": {"place": "borealis"}}, {"lot": "crate-1"})])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99200, "cr equity:contributed": -6000,
                              "cr asset:stock borealis lot": 6800})


class Back(Case):
    OWN = event("own", "gain", 1, {"how": "contributed", "goods": [goods("crate", 10, 3000)]}, {"place": "aurora"})

    def trip(self, number, time, start, end, units, cost):
        lot = f"haul-{number}"
        return [event(f"{lot}-a", "begin", time, {"as": "run", "goods": [goods("crate", units)], "from": {"place": start}}, {"lot": lot, "place": start}),
                event(f"{lot}-b", "spend", time, {"by": [{**CASH, "amount": str(cost)}], "into": [{"to": lot, "as": "fuel"}]}),
                event(f"{lot}-c", "yield", time + 1, {"how": "landed", "goods": [goods("crate", units)], "to": {"place": end}, "final": True}, {"lot": lot})]

    def move(self, name, time, start, end, units, **line):
        return event(name, "move", time, {"goods": [goods("crate", units, **line)], "from": {"place": start}, "to": {"place": end}})

    def bought(self, name, time, place, units, cost):
        return event(name, "buy", time, {"goods": [goods("crate", units, cost)], "by": [CASH]}, {"place": place})

    def costs(self, rows, **policy):
        found = defaultdict(int)
        for key, amount in balances(self.book([START, *rows], **policy), {"cr"}).items():
            account, *dims = key.split(" ")[1:]
            if account in ("asset:stock", "asset:writedown", "expense:freight"):
                found["freight" if account == "expense:freight" else " ".join(dims).replace(" crate", "")] += amount
        return dict(found)

    def test_goods_that_come_back_cost_what_they_did(self):
        rows = [self.OWN, *self.trip(1, 2, "aurora", "borealis", 10, 800), *self.trip(2, 5, "borealis", "aurora", 4, 500)]
        self.assertEqual(self.costs(rows), {"aurora": 4 * 300, "borealis": 3800 - 1520, "freight": 1520 + 500 - 1200})
        last = self.book([START, *rows])[-1]
        self.assertEqual([(code(move["from"]), code(move["to"]), move["amount"], move["basis"]) for move in last["moves"][:3]], [
            ("asset:wip", "expense:freight", "500", "allocated"), ("asset:stock", "expense:freight", "320", "allocated"), ("asset:stock", "asset:stock", "1200", "allocated")])
        self.assertEqual(self.costs(rows, pools="entity"), {"crate": 3800 - 1520 + 1200, "freight": 820})
        self.assertEqual(self.costs([*rows[:4], self.move("m", 5, "borealis", "aurora", 4)]), {"aurora": 1200, "borealis": 2280, "freight": 320})

    def test_no_circle_makes_goods_dearer(self):
        around = [*self.trip(1, 2, "aurora", "borealis", 10, 800), *self.trip(2, 5, "borealis", "quarry", 10, 500), *self.trip(3, 9, "quarry", "aurora", 10, 400)]
        self.assertEqual(self.costs([self.OWN, *around]), {"aurora": 3000, "freight": 800 + 500 + 400})
        self.assertEqual(self.costs([self.OWN, *self.trip(1, 2, "aurora", "aurora", 10, 500)]), {"aurora": 3000, "freight": 500})
        lands = {"how": "landed", "goods": [goods("crate", 6, place="borealis"), goods("crate", 4, place="aurora")], "final": True}
        self.assertEqual(self.costs([self.OWN, *self.trip(1, 2, "aurora", "aurora", 10, 1000)[:2], event("y", "yield", 5, lands, {"lot": "haul-1"})]),
                         {"borealis": 1800 + 600, "aurora": 1200, "freight": 400})

    def test_only_the_cost_of_moving_is_taken_out(self):
        rows = [self.OWN, *self.trip(1, 2, "aurora", "borealis", 4, 200), self.bought("b", 6, "borealis", 10, 5000), *self.trip(2, 9, "borealis", "aurora", 7, 350)]
        moving = round((6400 / 14 * 7 - 5000 / 14 * 7 - 1200 / 14 * 7 + 350) * 4 / 7)
        self.assertEqual(moving, 257)
        self.assertEqual(self.costs(rows), {"aurora": 1800 + 3200 + 350 - 257, "borealis": 3200, "freight": 257})

    def test_each_departure_counts_once_and_the_oldest_first(self):
        once = [self.OWN, *self.trip(1, 2, "aurora", "borealis", 4, 200), self.bought("b", 6, "borealis", 4, 1400), self.move("m", 7, "borealis", "aurora", 4)]
        self.assertEqual(self.costs(once), {"aurora": 1800 + 1400 - 100, "borealis": 1400, "freight": 100})
        self.assertEqual(self.costs([*once, self.move("n", 8, "borealis", "aurora", 4)]), {"aurora": 1800 + 1300 + 1400, "freight": 100})
        five = event("own", "gain", 1, {"how": "contributed", "goods": [goods("crate", 5, 1500)]}, {"place": "aurora"})
        rows = [five, *self.trip(1, 2, "aurora", "borealis", 5, 100), self.bought("b", 6, "aurora", 5, 2500), *self.trip(2, 8, "aurora", "borealis", 5, 100)]
        first, second = self.move("m", 20, "borealis", "aurora", 5), self.move("n", 21, "borealis", "aurora", 5)
        self.assertEqual(self.costs([*rows, first]), {"aurora": 2100 - 100, "borealis": 2100, "freight": 100})
        self.assertEqual(self.costs([*rows, first, second]), {"aurora": 2000 + 2100, "freight": 100})

    def test_what_leaves_takes_only_its_own_freight_along(self):
        out, home = [self.OWN, *self.trip(1, 2, "aurora", "borealis", 10, 800)], lambda time, units: self.move("home", time, "borealis", "aurora", units)
        deal = lambda name, kind, time, amount: event(name, kind, time, {"goods": [goods("crate", 10, amount)], "by": [CASH]}, {"place": "borealis", "party": "vega"})
        used = lambda *units: event("a", "use", 6, {"goods": [goods("crate", some) for some in units], "into": [{"as": "supplies"}]}, {"place": "borealis"})
        bought, back, dear = deal("b", "buy", 5, 5000), deal("s", "sell", 6, 5200), self.bought("d", 7, "borealis", 5, 4000)
        self.assertEqual(self.costs([*out, bought, back, home(8, 10)]), {"aurora": 3000, "freight": 800})
        move = lambda unit, amount, start, end, **more: {"unit": unit, "amount": str(amount), "from": {"account": start, "place": "borealis", **more}, "to": {"account": end, "place": "borealis", **more}}
        by_hand = event("p", "post", 6, {"moves": [move("item:crate", 5, "held:free", "out:used"), move("cr", 1900, "asset:stock", "expense:supplies", item="crate")]})
        for half in ([bought, used(5), back], [by_hand]):
            with self.subTest(half_is_used=half[-1]["kind"]):
                self.assertEqual(self.costs([*out, *half, dear, home(8, 10)]), {"aurora": 1900 + 4000 - 400, "freight": 400})
        self.assertEqual(self.costs([*out, self.move("half", 5, "borealis", "aurora", 5), dear, home(8, 10)]), {"aurora": 1500 + 1900 + 4000 - 200, "freight": 400 + 200})
        few = event("own", "gain", 1, {"how": "contributed", "goods": [goods("crate", 3, 2)]}, {"place": "aurora"})
        self.assertEqual((near(5, 3, 1), near(5 - 2, 2, 1)), (2, 2))
        self.assertEqual(self.costs([few, *self.trip(1, 2, "aurora", "borealis", 3, 5), used(1, 1), self.bought("d", 7, "borealis", 1, 10), home(8, 2)]), {"aurora": 2 + 10 - 1, "freight": 5 - 2 - 2})
        again = [*out, self.move("half", 5, "borealis", "aurora", 5), self.bought("d", 7, "aurora", 5, 4000), self.move("out", 8, "aurora", "borealis", 10)]
        self.assertEqual(self.costs(again), {"borealis": 1900 + 1500 + 4000, "freight": 400})

    def test_goods_that_were_written_down_leave_with_their_freight_once(self):
        less = event("i", "impair", 5, {"cause": "price", "goods": [goods("crate", 10, 1901)]}, {"place": "borealis"})
        sold = event("s", "sell", 6, {"goods": [goods("crate", 5, 5000)], "by": [CASH]}, {"place": "borealis", "party": "vega"})
        self.assertEqual([near(whole, 10, 5) for whole in (3802 - 1901, 1901, 802)], [951, 951, 401])
        rows = [self.OWN, *self.trip(1, 2, "aurora", "borealis", 10, 802), less, sold, self.bought("d", 7, "borealis", 5, 10000), self.move("home", 8, "borealis", "aurora", 10)]
        self.assertEqual(self.costs(rows), {"aurora": 3802 - 951 - 951 - 950 + 10000 - 401, "freight": 401})

    def test_a_late_receipt_changes_nothing_about_what_came_back(self):
        rows = [self.OWN, *self.trip(1, 2, "aurora", "borealis", 4, 200), self.bought("b", 6, "borealis", 4, 1400), self.move("m", 7, "borealis", "aurora", 4), self.move("n", 8, "borealis", "aurora", 4)]
        for time in range(1, 9):
            late = event("late", "spend", time, {"by": [{**CASH, "amount": "9"}], "into": [{"as": "fee"}]}, known=20)
            with self.subTest(time=time):
                self.assertEqual(self.costs([*rows[:-1], late]), {"aurora": 1800 + 1400 - 100, "borealis": 1400, "freight": 100})
                self.assertEqual(self.costs([*rows, late]), {"aurora": 1800 + 1300 + 1400, "freight": 100})

    def test_of_two_departures_of_one_moment_the_name_says_which_comes_back(self):
        dear = event("z", "buy", 2, {"goods": [goods("crate", 5, 2500)], "by": [CASH], "to": {"place": "aurora", "lot": "box"}}, {"place": "aurora"})
        leaves = lambda lot, hold: [event(f"{lot}-out", "begin", 2, {"as": "run", "goods": [goods("crate", 5)], "from": hold}, {"lot": lot, "place": "aurora"}),
                                    event(f"{lot}-fuel", "spend", 3, {"by": [{**CASH, "amount": "500"}], "into": [{"to": lot, "as": "fuel"}]}),
                                    event(f"{lot}-in", "yield", 4, {"how": "landed", "goods": [goods("crate", 5)], "to": {"place": "borealis"}, "final": True}, {"lot": lot})]
        rows = [self.OWN, dear, *leaves("b", {"place": "aurora"}), *leaves("a", {"place": "aurora", "lot": "box"})]
        self.assertEqual([entry["id"] for entry in self.book([START, *rows])][2:5], ["b-out", "z", "a-out"])
        first, second = self.move("m", 5, "borealis", "aurora", 5), self.move("n", 6, "borealis", "aurora", 5)
        self.assertEqual(self.costs([*rows, first]), {"aurora": 1500 + 2500, "borealis": 2500})
        self.assertEqual(self.costs([*rows, first, second]), {"aurora": 1500 + 2500 + 2500 - 500, "freight": 500})

    def test_a_week_is_the_limit(self):
        out = [self.OWN, *self.trip(1, 2, "aurora", "borealis", 10, 800)]
        self.assertEqual(self.costs([*out, self.move("m", 2 + WEEK, "borealis", "aurora", 10)]), {"aurora": 3000, "freight": 800})
        self.assertEqual(self.costs([*out, self.move("m", 3 + WEEK, "borealis", "aurora", 10)]), {"aurora": 3800})
        unknown = {**self.move("m", None, "borealis", "aurora", 4, ), "observedMs": "9", "admittedMs": "9"}
        self.assertEqual([move["amount"] for move in self.book([START, *out, unknown])[-1]["moves"]], ["1520", "4"])

    def test_a_policy_says_how_long_goods_may_be_away(self):
        self.with_limits()
        rows = lambda days: [self.OWN, *self.trip(1, 2, "aurora", "borealis", 10, 800), self.move("m", 2 + days * WEEK // 7, "borealis", "aurora", 10)]
        for days, idle, wanted in ((9, 8, {"aurora": 3800}), (9, 9, {"aurora": 3000, "freight": 800}), (9, None, {"aurora": 3800}), (7, None, {"aurora": 3000, "freight": 800}),
                                   (7, 1, {"aurora": 3000, "freight": 800})):
            with self.subTest(days=days, idle=idle):
                self.assertEqual(self.costs(rows(days), limits=self.idle(idle)), wanted)

    def test_a_shipment_that_returns_leaves_its_fee_behind(self):
        sent = [self.OWN, event("p", "begin", 2, {"as": "parcel", "goods": [goods("crate", 10)], "from": {"place": "aurora"}}, {"lot": "box-1", "party": "kestrel"}),
                event("f", "spend", 2, {"by": [{**CASH, "amount": "80"}], "into": [{"to": "box-1"}]})]
        home = {"to": {"place": "aurora"}}
        for kind, data in (("close", {**home, "into": [{"as": "freight"}]}), ("yield", {**home, "goods": [goods("crate", 10)], "final": True})):
            self.assertEqual(self.costs([*sent, event("e", kind, 3, data, {"lot": "box-1"})]), {"aurora": 3000, "freight": 80})

    def test_cost_that_joined_goods_on_the_shelf_is_a_cost_of_moving(self):
        fuel = event("fuel", "gain", 1, {"how": "contributed", "goods": [goods("fuel", 5, 250)]}, {"place": "borealis"})
        rows = [self.OWN, fuel, self.move("m", 2, "aurora", "borealis", 10),
                event("s", "spend", 3, {"by": [{**CASH, "amount": "800"}], "into": [{"as": "stock", "item": "crate"}]}, {"place": "borealis"}),
                event("u", "use", 3, {"goods": [goods("fuel", 5)], "into": [{"as": "stock", "item": "crate"}]}, {"place": "borealis"})]
        self.assertEqual(self.costs(rows), {"borealis": 3000 + 800 + 250})
        self.assertEqual(self.costs([*rows, self.move("n", 4, "borealis", "aurora", 10)]), {"aurora": 3000, "freight": 1050})

    def test_goods_written_down_come_back_written_down(self):
        rows = [self.OWN, event("i", "impair", 1, {"cause": "price", "goods": [goods("crate", 10, 500)]}, {"place": "aurora"}),
                *self.trip(1, 2, "aurora", "borealis", 10, 800), self.move("m", 5, "borealis", "aurora", 10)]
        self.assertEqual(self.costs(rows[:5]), {"borealis": 3800 - 500})
        self.assertEqual(self.costs(rows), {"aurora": 3000 - 500, "freight": 800})

    def test_a_lot_at_a_place_is_on_the_shelf_of_that_place(self):
        out = [self.OWN, *self.trip(1, 2, "aurora", "borealis", 10, 800)]
        job = event("j", "begin", 5, {"as": "job", "goods": [goods("crate", 4)], "from": {"place": "borealis"}}, {"lot": "job-1", "place": "aurora"})
        self.assertEqual(self.costs([*out, job]), {"borealis": 2280, "aurora": 1200, "freight": 320})
        shelf = [self.OWN, event("r", "begin", 2, {"as": "reserve", "goods": [goods("crate", 10)], "from": {"place": "aurora"}}, {"lot": "kept-1", "place": "aurora"}),
                 event("s", "spend", 3, {"by": [{**CASH, "amount": "70"}], "into": [{"as": "stock", "item": "crate", "lot": "kept-1"}]}, {"place": "aurora"}),
                 event("e", "close", 4, {"to": {"place": "aurora"}}, {"lot": "kept-1"})]
        self.assertEqual(self.costs(shelf), {"aurora": 3070})

    def test_goods_of_a_closed_trip_are_there_before_they_are_sold(self):
        rows = [self.OWN, self.trip(1, 2, "aurora", "borealis", 10, 0)[0], self.bought("b", 3, "borealis", 10, 5000),
                event("z", "close", 5, {"to": {"place": "borealis"}}, {"lot": "haul-1"}),
                event("a", "sell", 5, {"goods": [goods("crate", 10, 9000)], "by": [CASH]}, {"place": "borealis", "party": "vega"})]
        self.assertEqual(self.costs(rows), {"borealis": (3000 + 5000) // 2})

    def test_missing_goods_that_turn_up_elsewhere_have_left_too(self):
        rows = [self.OWN, event("g", "gap", 2, {"how": "missing", "goods": [goods("crate", 10)]}, {"place": "aurora"}), self.move("m", 2, "aurora", "borealis", 10, of="g")]
        self.assertEqual(self.costs([*rows, *self.trip(1, 5, "borealis", "aurora", 10, 500)]), {"aurora": 3000, "freight": 500})


class Friends(Case):
    TIES = [{"id": "pilot-5", "kind": "related"}, {"id": "pilot-6", "kind": "related"}, {"id": "vega", "kind": "independent"}, {"id": "kestrel", "kind": "independent"}]
    PLATES = event("own", "gain", 1, {"how": "contributed", "goods": [goods("plate", 10, 8000)]}, {"place": "aurora", "party": "pilot-6"})
    SHIP = event("ship", "open", 0, {"plant": [{"lot": "ship-1", "item": "hauler", "place": "aurora", "amount": "8000"}]})

    def left(self, *rows, **policy):
        entries = self.book([START, *rows], **{"parties": self.TIES, **policy})
        return {key[3:]: amount for key, amount in balances(entries, {"cr"}).items() if key != "cr equity:opening"}

    def ship(self, name, kind, time, amount, lot, party="pilot-5", **more):
        return event(name, kind, time, {"plant": [{"lot": lot, **({} if amount is None else {"amount": str(amount)}), **more}], "by": [CASH]}, {"place": "aurora", "party": party})

    def plates(self, name, kind, time, units, amount, party="pilot-5", **more):
        return event(name, kind, time, {"goods": [goods("plate", units, amount)], "by": [CASH], **more}, {"place": "aurora", "party": party})

    def gift(self, name, time, units, party="pilot-5", word="distributed", **line):
        return event(name, "use", time, {"goods": [goods("plate", units, **line)], "into": [{"as": word}]}, {"place": "aurora", "party": party})

    def back(self, name, time, units, amount=None, how="contributed", party="pilot-5"):
        return event(name, "gain", time, {"how": how, "goods": [goods("plate", units, amount)]}, {"place": "aurora", "party": party})

    def test_a_ship_that_is_sold_and_bought_back_was_not_sold(self):
        sold = self.ship("s", "sell", 2, 50000, "ship-1")
        again = lambda amount, time=4, lot="ship-2", party="pilot-5": self.left(self.SHIP, sold, self.ship("b", "buy", time, amount, lot, party, item="hauler"))
        self.assertEqual(again(50000), {"asset:cash treasury": 100000, "asset:plant aurora hauler ship-2": 8000})
        self.assertEqual(again(50000, lot="ship-1"), {"asset:cash treasury": 100000, "asset:plant aurora hauler ship-1": 8000})
        self.assertEqual(again(51000), {"asset:cash treasury": 99000, "asset:plant aurora hauler ship-2": 8000, "expense:other aurora hauler ship-2 pilot-5": 1000})
        self.assertEqual(again(30000), {"asset:cash treasury": 120000, "asset:plant aurora hauler ship-2": 8000, "revenue:gain aurora hauler ship-2 pilot-5": -20000})
        stays = {"asset:cash treasury": 100000, "asset:plant aurora hauler ship-2": 50000, "revenue:gain aurora hauler ship-1 pilot-5": -42000}
        self.assertEqual(again(50000, 3 + WEEK), stays)
        self.assertEqual(again(50000, party="vega"), stays)
        cheap = self.ship("s", "sell", 2, 5000, "ship-1", "vega")
        self.assertEqual(self.left(self.SHIP, cheap), {"asset:cash treasury": 105000, "expense:impairment:disposal aurora hauler ship-1 vega": 3000})
        self.assertEqual(self.left(self.SHIP, cheap, self.ship("b", "buy", 4, 6000, "ship-2", "vega", item="hauler")), {
            "asset:cash treasury": 99000, "asset:plant aurora hauler ship-2": 8000, "expense:other aurora hauler ship-2 vega": 1000})
        self.refuse([START, self.SHIP, event("l", "lose", 2, {"cause": "raid", "plant": [{"lot": "ship-1"}]}), self.ship("b", "buy", 4, 50000, "ship-1", item="hauler")], "ship-1 exists already")
        units = balances(self.book([START, self.SHIP, sold, self.ship("b", "buy", 4, 50000, "ship-2", item="hauler")]))
        self.assertEqual({key: amount for key, amount in units.items() if key.startswith("item:")}, {"item:hauler in:opening aurora": -1, "item:hauler held:service aurora ship-2": 1})

    def test_a_ship_that_goes_back_for_another_one_leaves_it_its_cost_and_its_mark(self):
        bought = self.ship("b", "buy", 1, 8000, "ship-1", "pilot-6", item="hauler")
        away = lambda name, time, lot, party: event(name, "close", time, {"into": [{"as": "distributed"}]}, {"place": "aurora", "lot": lot, "item": "hauler", "party": party})
        seen = event("n", "count", 6, {"goods": [goods("hauler", 1, lot="ship-1")]}, {"place": "foundry"})
        left, first = away("h", 9, "ship-2", "pilot-6"), away("g", 3, "ship-1", "pilot-5")
        gain, back = {"revenue:gain aurora hauler ship-2 pilot-6": -8000}, {"equity:distributed pilot-6": 8000}
        for name, rows, money, place in (("known", [bought, left], {}, "aurora"), ("unknown", [bought, first, seen, left], {**gain, "equity:distributed pilot-5": 8000}, "foundry")):
            with self.subTest(cost_of_the_one_that_stays=name):
                units = balances(self.book([START, *rows], parties=self.TIES))
                self.assertEqual(self.left(*rows), {"asset:cash treasury": 92000, **back, **money})
                marks = {key: amount for key, amount in units.items() if key.startswith("unpriced:")}
                self.assertEqual(marks.pop(f"unpriced:hauler held:service {place} ship-1"), units[f"item:hauler held:service {place} ship-1"])
                self.assertEqual(marks, {"unpriced:hauler in:found aurora ship-2": -1} if name == "known" else {
                    "unpriced:hauler in:found foundry ship-1": -1, "unpriced:hauler in:found aurora ship-2": -1, "unpriced:hauler in:bought aurora ship-2 pilot-6": 1})

    def test_the_one_that_stays_takes_neither_the_wear_nor_the_mark_of_the_other(self):
        worn = [self.SHIP, self.ship("b", "buy", 2, 50000, "ship-2", item="hauler", life={"in": "jumps", "units": "10"}),
                event("w", "wear", 3, {"units": "5", "into": [{"as": "wear"}]}, {"lot": "ship-2"}), self.ship("s", "sell", 4, 40000, "ship-1")]
        self.assertEqual(self.left(*worn), {"asset:cash treasury": 90000, "asset:plant aurora hauler ship-2": 8000, "expense:wear aurora ship-2": 25000, "revenue:gain aurora hauler ship-1 pilot-5": 25000 - 40000})
        away = lambda name, time, lot, party: event(name, "close", time, {"into": [{"as": "distributed"}]}, {"place": "aurora", "lot": lot, "item": "hauler", "party": party})
        rows = [event("own", "open", 0, {"plant": [{"lot": "ship-2", "item": "hauler", "place": "aurora", "amount": "5000"}]}), self.ship("b", "buy", 1, 8000, "ship-1", "pilot-6", item="hauler"),
                away("g", 3, "ship-1", "pilot-5"), event("n", "count", 6, {"goods": [goods("hauler", 1, lot="ship-1")]}, {"place": "foundry"}), away("h", 9, "ship-2", "pilot-6")]
        self.assertEqual(self.left(*rows), {"asset:cash treasury": 92000, "asset:plant foundry hauler ship-1": 5000, "equity:distributed pilot-5": 8000, "equity:distributed pilot-6": 8000,
                                            "revenue:gain aurora hauler ship-2 pilot-6": -8000})
        self.assertEqual(balances(self.book([START, *rows], parties=self.TIES), {"unpriced:hauler"}), {"unpriced:hauler in:found foundry ship-1": -1, "unpriced:hauler in:bought aurora ship-2 pilot-6": 1})

    def test_a_ship_that_a_party_had_for_some_days_stands_in_one_place_with_its_cost(self):
        there = lambda name, kind, time, place, data, **at: event(name, kind, time, data, {"place": place, "party": "pilot-5", **at})
        gift = there("g", "close", 3, "foundry", {"into": [{"as": "distributed"}]}, lot="ship-1")
        sold = there("s", "sell", 3, "foundry", {"plant": [{"lot": "ship-1", "amount": "8000"}], "by": [CASH]})
        again = there("b", "buy", 5, "borealis", {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "8000"}], "by": [CASH]})
        for name, first, place in (("given", gift, "foundry"), ("sold", sold, "aurora")):
            with self.subTest(first=name):
                entries = self.book([START, self.SHIP, first, again], parties=self.TIES)
                dated = balances([entry for entry in entries if int(entry["effectiveMs"]) < 5])
                self.assertEqual({key: amount for key, amount in dated.items() if "ship-1" in key and not key.startswith("cr liability")}, {
                    f"cr asset:plant {place} hauler ship-1": 8000, f"item:hauler held:away {place} ship-1 pilot-5": 1})
                self.assertEqual({key: amount for key, amount in balances(entries).items() if "ship-1" in key and "expense:other" not in key}, {
                    "cr asset:plant borealis hauler ship-1": 8000, "item:hauler held:service borealis ship-1": 1})

    def test_a_ship_that_is_sold_and_bought_back_in_one_moment_was_not_sold(self):
        here = {"place": "aurora", "party": "pilot-5"}
        sold = lambda name: self.ship(name, "sell", 5, 50000, "ship-1")
        bought = lambda name, amount: self.ship(name, "buy", 5, amount, "ship-1", item="hauler")
        away = event("s", "close", 5, {"into": [{"as": "distributed"}]}, {**here, "lot": "ship-1"})
        brought = event("b", "gain", 5, {"how": "contributed", "plant": [{"lot": "ship-1", "item": "hauler", "amount": None}]}, here)
        berth = event("i", "begin", 1, {"as": "right", "cash": [{"place": "treasury", "amount": "900"}]}, {**here, "lot": "berth-1", "item": "berth", "party": "guild"})
        gone = event("s", "sell", 5, {"plant": [{"lot": "berth-1", "amount": "1500"}], "by": [CASH]}, here)
        again = event("b", "begin", 5, {"as": "right", "cash": [{"place": "treasury", "amount": "1500"}]}, {**here, "lot": "berth-1", "item": "berth"})
        kept, cost = {"asset:plant aurora hauler ship-1": 8000}, lambda lot, item="hauler": f"expense:other aurora {item} {lot} pilot-5"
        for name, rows, wanted in (("sold", [sold("s"), bought("b", 51000)], {"asset:cash treasury": 99000, **kept, cost("ship-1"): 1000}),
                                   ("sold by an earlier name", [sold("a"), bought("b", 51000)], {"asset:cash treasury": 99000, **kept, cost("ship-1"): 1000}),
                                   ("given", [away, brought], {"asset:cash treasury": 100000, **kept})):
            with self.subTest(first=name):
                self.assertEqual(self.left(self.SHIP, *rows), wanted)
                ship = {key: amount for key, amount in balances(self.book([START, self.SHIP, *rows], parties=self.TIES)).items() if key.startswith("item:")}
                self.assertEqual(ship, {"item:hauler in:opening aurora": -1, "item:hauler held:service aurora ship-1": 1})
        self.assertEqual(self.left(berth, gone, again), {"asset:cash treasury": 99100, "asset:right berth-1 pilot-5": 900})

    def test_a_module_that_was_sold_with_its_ship_comes_back_alone(self):
        fitted = event("l", "buy", 1, {"goods": [goods("laser", 1, 2000)], "to": {"lot": "ship-1"}, "by": [CASH]}, {"place": "aurora"})
        sold = self.ship("s", "sell", 2, 15000, "ship-1")
        self.assertEqual(self.left(self.SHIP, fitted, sold), {"asset:cash treasury": 113000, "revenue:gain aurora hauler ship-1 pilot-5": -4000 - 1000})
        back = event("b", "buy", 4, {"goods": [goods("laser", 1, 3500)], "by": [CASH]}, {"place": "aurora", "party": "pilot-5"})
        self.assertEqual(self.left(self.SHIP, fitted, sold, back), {
            "asset:cash treasury": 109500, "asset:stock aurora laser": 2000, "revenue:gain aurora hauler ship-1 pilot-5": -4000, "expense:other aurora laser pilot-5": 500})
        pair = event("l", "buy", 1, {"goods": [goods("laser", 2, 2000)], "to": {"lot": "ship-1"}, "by": [CASH]}, {"place": "aurora"})
        both = event("b", "buy", 4, {"goods": [goods("laser", 2, 6000)], "by": [CASH]}, {"place": "aurora", "party": "pilot-5"})
        self.assertEqual(self.left(self.SHIP, pair, self.ship("s", "sell", 2, 14000, "ship-1"), both, quotes=[quote("laser", 5000, 1)]), {
            "asset:cash treasury": 98000 + 14000 - 6000, "asset:stock aurora laser": 2000})
        free = [event("own", "gain", 1, {"how": "given", "plant": [{"lot": "ship-1", "item": "hauler", "amount": None}]}, {"place": "aurora"}),
                event("l", "gain", 1, {"how": "mined", "goods": [goods("laser", 1, None)], "to": {"lot": "ship-1"}}, {"place": "aurora"}),
                self.ship("s", "sell", 2, 5000, "ship-1"), event("b", "buy", 4, {"goods": [goods("laser", 1, 5000)], "by": [CASH]}, {"place": "aurora", "party": "pilot-5"})]
        self.assertEqual(self.left(*free, quotes=[quote("laser", 3000, 1)]), {"asset:cash treasury": 100000})
        self.assertEqual(self.left(*free), {"asset:cash treasury": 100000, "revenue:gain aurora hauler ship-1 pilot-5": -2500, "expense:other aurora laser pilot-5": 2500})

    def test_a_permit_that_is_sold_and_bought_back_was_not_sold(self):
        permit = lambda name, time, amount, lot, party: event(name, "begin", time, {"as": "right", "cash": [{"place": "treasury", "amount": str(amount)}]}, {"lot": lot, "item": "permit", "party": party})
        sold = event("s", "sell", 2, {"plant": [{"lot": "permit-1", "amount": "9000"}], "by": [CASH]}, {"party": "vega"})
        rows = [permit("p", 1, 6000, "permit-1", "kestrel"), sold]
        self.assertEqual(self.left(*rows), {"asset:cash treasury": 103000, "revenue:gain permit permit-1 vega": -3000})
        self.assertEqual(self.left(*rows, permit("b", 3, 9500, "permit-2", "vega")), {"asset:cash treasury": 93500, "asset:right permit-2 vega": 6000, "expense:other permit permit-2 vega": 500})
        self.assertEqual(self.left(*rows, permit("b", 3, 9500, "permit-2", "kestrel")), {"asset:cash treasury": 93500, "asset:right permit-2 kestrel": 9500, "revenue:gain permit permit-1 vega": -3000})
        paid = event("b", "pay", 3, {"from": [{**CASH, "amount": "9500"}], "to": [{"as": "right", "lot": "permit-2"}]}, {"item": "permit", "party": "vega"})
        self.assertEqual(self.left(*rows, paid), {"asset:cash treasury": 93500, "asset:right permit-2 vega": 6000, "expense:other permit permit-2 vega": 500})

    def test_a_buyer_who_joins_paid_the_price_in(self):
        sold = self.plates("s", "sell", 2, 10, 10000)
        own, joined = {"equity:contributed pilot-6": -8000}, {"equity:contributed pilot-5": -10000}
        for amount, how in ((10000, "contributed"), (None, "contributed"), (None, "given")):
            self.assertEqual(self.left(self.PLATES, sold, self.back("j", 4, 10, amount, how)), {**own, **joined, "asset:cash treasury": 110000, "asset:stock aurora plate": 8000})
        out = event("out", "pay", 5, {"from": [{**CASH, "amount": "10000"}], "to": [{"as": "distributed"}]}, {"party": "pilot-5"})
        self.assertEqual(self.left(self.PLATES, sold, self.back("j", 4, 10), out), {**own, "asset:cash treasury": 100000, "asset:stock aurora plate": 8000})
        self.assertEqual(self.left(self.PLATES, self.plates("s", "sell", 2, 10, 10000, "guests"), self.back("j", 4, 10, how="given", party="guests")), {
            **own, "equity:contributed guests": -10000, "asset:cash treasury": 110000, "asset:stock aurora plate": 8000})
        self.assertEqual(self.left(self.PLATES, sold, self.back("j", 4, 12, 10900)), {**own, "equity:contributed pilot-5": -10900, "asset:cash treasury": 110000, "asset:stock aurora plate": 8900})
        self.assertEqual(self.left(self.PLATES, sold, self.back("j", 4, 4)), {
            **own, "equity:contributed pilot-5": -4000, "asset:cash treasury": 110000, "asset:stock aurora plate": 3200,
            "revenue:goods aurora plate pilot-5": -6000, "expense:goods aurora plate pilot-5": 4800})
        support = self.plates("s", "sell", 2, 10, 10000, "vega")
        self.assertEqual(self.left(self.PLATES, support, self.back("j", 4, 10, how="given", party="vega")), {
            **own, "revenue:support aurora plate vega": -10000, "asset:cash treasury": 110000, "asset:stock aurora plate": 8000})
        self.refuse([START, self.PLATES, sold, self.back("j", 4, 10, 9999)], "pilot-5 had paid 10000 for the plate that comes back, not 9999", parties=self.TIES)

    def test_a_sale_comes_back_piece_by_piece(self):
        own, sold = {"equity:contributed pilot-6": -8000}, self.plates("s", "sell", 2, 10, 10000)
        self.assertEqual(self.left(self.PLATES, sold, self.plates("b", "buy", 4, 4, 4000), self.plates("c", "buy", 5, 6, 6000)), {
            **own, "asset:cash treasury": 100000, "asset:stock aurora plate": 8000})
        more = event("b", "buy", 4, {"goods": [goods("plate", 12, 12000, of="s")], "by": [CASH]}, {"place": "aurora", "party": "pilot-5"})
        self.assertEqual(self.left(self.PLATES, sold, more), {**own, "asset:cash treasury": 98000, "asset:stock aurora plate": 8000 + 2000})

    def test_goods_of_strangers_at_another_place_are_other_goods(self):
        own, plates = {"equity:contributed pilot-6": -8000}, lambda name, kind, place, amount, **more: event(
            name, kind, 2 if kind == "sell" else 4, {"goods": [goods("plate", 10, amount, **more)], "by": [CASH]}, {"place": place, "party": "vega"})
        sold = {"asset:cash treasury": 99500, "revenue:goods aurora plate vega": -10000, "expense:goods aurora plate vega": 8000, "asset:stock borealis plate": 10500}
        back = {"asset:cash treasury": 99500, "asset:stock borealis plate": 8000, "expense:other borealis plate vega": 500}
        for kind, left in (("independent", sold), ("autonomous", sold), ("authority", sold), ("related", back), (None, back)):
            ties = [{"id": "pilot-6", "kind": "related"}, *([{"id": "vega", "kind": kind}] if kind else [])]
            with self.subTest(kind=kind):
                self.assertEqual(self.left(self.PLATES, plates("s", "sell", "aurora", 10000), plates("b", "buy", "borealis", 10500), parties=ties), {**own, **left})
        self.assertEqual(self.left(self.PLATES, plates("s", "sell", "aurora", 10000), plates("b", "buy", "borealis", 10500, of="s")), {**own, **back})
        given, brought = self.gift("g", 2, 10, "vega", "aid"), event("j", "gain", 4, {"how": "given", "goods": [goods("plate", 10, None)]}, {"place": "borealis", "party": "vega"})
        self.assertEqual(self.left(self.PLATES, given, brought), {**own, "asset:cash treasury": 100000, "expense:aid aurora plate vega": 8000})

    def test_a_ship_of_strangers_at_another_place_is_another_ship(self):
        both = lambda place: {"asset:cash treasury": 90000, f"asset:plant {place} hauler ship-2": 60000, "revenue:gain aurora hauler ship-1 vega": -42000}
        back = lambda place: {"asset:cash treasury": 90000, f"asset:plant {place} hauler ship-2": 8000, f"expense:other {place} hauler ship-2 vega": 10000}
        again = lambda place, **more: event("b", "buy", 4, {"plant": [{"lot": "ship-2", "item": "hauler", "amount": "60000", **more}], "by": [CASH]}, {"place": place, "party": "vega"})
        ties, sold = lambda kind: [{"id": "vega", "kind": kind}], self.ship("s", "sell", 2, 50000, "ship-1", "vega")
        landed = event("b", "buy", 4, {"plant": [{"lot": "ship-2", "item": "hauler", "amount": "60000"}], "to": {"place": "borealis"}, "by": [CASH]}, {"place": "aurora", "party": "vega"})
        flown = event("m", "move", 1, {"plant": [{"lot": "ship-1"}], "to": {"place": "borealis"}})
        for kind in ("independent", "autonomous", "authority"):
            with self.subTest(kind=kind):
                for bought, left in ((again("borealis"), both), (landed, both), (again("aurora"), back), (again("borealis", of="s"), back)):
                    self.assertEqual(self.left(self.SHIP, sold, bought, parties=ties(kind)), left("aurora" if bought["at"]["place"] == "aurora" and bought is not landed else "borealis"))
                there = {key.replace("aurora hauler ship-1", "borealis hauler ship-1"): amount for key, amount in both("aurora").items()}
                self.assertEqual(self.left(self.SHIP, flown, sold, again("aurora"), parties=ties(kind)), there)
        for some in (ties("related"), []):
            self.assertEqual(self.left(self.SHIP, sold, again("borealis"), parties=some), back("borealis"))
        permit = lambda name, time, amount, lot, place, party="vega": event(name, "begin", time, {"as": "right", "cash": [{"place": "treasury", "amount": str(amount)}]}, {"lot": lot, "item": "permit", "party": party, "place": place})
        sold, own = event("s", "sell", 2, {"plant": [{"lot": "permit-1", "amount": "9000"}], "by": [CASH]}, {"party": "vega"}), permit("p", 1, 6000, "permit-1", "aurora", "guild")
        stands = {"asset:cash treasury": 100000 - 6000 + 9000 - 9500, "asset:right permit-2 vega": 9500, "revenue:gain aurora permit permit-1 vega": -3000}
        self.assertEqual(self.left(own, sold, permit("b", 3 + WEEK, 9500, "permit-2", "borealis"), parties=ties("authority")), stands)
        paid = event("b", "pay", 3, {"from": [{**CASH, "amount": "9500"}], "to": [{"as": "right", "lot": "permit-2"}]}, {"item": "permit", "party": "vega", "place": "borealis"})
        for again in (permit("b", 3, 9500, "permit-2", "borealis"), paid):
            self.assertEqual(self.left(own, sold, again, parties=ties("authority")), {
                "asset:cash treasury": 100000 - 6000 + 9000 - 9500, "asset:right permit-2 vega": 6000, "expense:other borealis permit permit-2 vega": 500})
        self.assertEqual(self.left(permit("p", 1, 6000, "permit-1", "aurora"), sold, permit("b", 3, 9500, "permit-2", "borealis"), parties=ties("authority")), stands)

    OWN = {"equity:contributed pilot-6": -8000}

    def back_to(self, bought, paid, sold, got, later=4, party="pilot-5", buyer=None, before=(), **more):
        return self.left(self.PLATES, *before, self.plates("b", "buy", 2, bought, paid, party), self.plates("s", "sell", later, sold, got, buyer or party, **more))

    def test_what_goes_back_to_its_seller_was_not_bought(self):
        cash, stock = lambda amount: {**self.OWN, "asset:cash treasury": 100000 + amount}, "asset:stock aurora plate"
        self.assertEqual(self.back_to(10, 21000, 10, 20000), {**cash(-1000), stock: 8000, "expense:other aurora plate pilot-5": 1000})
        self.assertEqual(self.back_to(10, 21000, 10, 22000), {**cash(1000), stock: 8000, "revenue:gain aurora plate pilot-5": -1000})
        self.assertEqual(self.back_to(10, 21000, 10, 21000), {**cash(0), stock: 8000})
        self.assertEqual(self.back_to(10, 21000, 10, 20000, 2 + WEEK), {**cash(-1000), stock: 8000, "expense:other aurora plate pilot-5": 1000})
        sale = lambda party: {**cash(-1000), stock: 10 * 1450, f"revenue:goods aurora plate {party}": -20000, f"expense:goods aurora plate {party}": 10 * (8000 + 21000) // 20}
        self.assertEqual(self.back_to(10, 21000, 10, 20000, 3 + WEEK), sale("pilot-5"))
        self.assertEqual(self.back_to(10, 21000, 10, 20000, buyer="kestrel"), sale("kestrel"))
        self.assertEqual(self.back_to(4, 8400, 10, 20000), {
            **cash(20000 - 8400), stock: 4 * 800, "expense:other aurora plate pilot-5": 8400 - 8000,
            "revenue:goods aurora plate pilot-5": -(20000 - 8000), "expense:goods aurora plate pilot-5": 6 * 800})
        units = balances(self.book([START, self.PLATES, self.plates("b", "buy", 2, 4, 8400), self.plates("s", "sell", 4, 10, 20000)]), {"item:plate"})
        self.assertEqual(units, {"item:plate in:given aurora pilot-6": -10, "item:plate out:sold aurora pilot-5": 6, "item:plate held:free aurora": 4})
        self.assertEqual(self.back_to(10, 21000, 4, 8000), {**cash(8000 - 21000), stock: 8000 + 6 * 2100, "expense:other aurora plate pilot-5": 4 * 2100 - 8000})

    def test_what_went_back_first_is_matched_with_the_oldest_purchase(self):
        rows = [self.PLATES, self.plates("b", "buy", 2, 3, 600), self.plates("c", "buy", 3, 3, 900), self.plates("s", "sell", 4, 4, 1000)]
        self.assertEqual(self.left(*rows), {**self.OWN, "asset:cash treasury": 99500, "asset:stock aurora plate": 8000 + 2 * 300, "revenue:gain aurora plate pilot-5": 600 + 300 - 1000})
        self.assertEqual(self.left(*rows, self.plates("t", "sell", 5, 3, 1200)), {
            **self.OWN, "asset:cash treasury": 100700, "asset:stock aurora plate": 9 * 800, "revenue:gain aurora plate pilot-5": (900 - 1000) + (600 - 800),
            "revenue:goods aurora plate pilot-5": -400, "expense:goods aurora plate pilot-5": 800})
        again = [self.PLATES, self.plates("b", "buy", 2, 10, 21000), self.plates("s", "sell", 3, 10, 20000), self.plates("r", "buy", 4, 10, 22000)]
        self.assertEqual(self.left(*again), {**self.OWN, "asset:cash treasury": 77000, "asset:stock aurora plate": 8000 + 22000, "expense:other aurora plate pilot-5": 1000})
        self.assertEqual(self.left(*again, self.plates("t", "sell", 5, 10, 22000)), {**self.OWN, "asset:cash treasury": 99000, "asset:stock aurora plate": 8000, "expense:other aurora plate pilot-5": 1000})
        gone = event("l", "lose", 3, {"cause": "raid", "goods": [goods("plate", 12)]}, {"place": "aurora"})
        lost = {**self.OWN, "expense:loss:raid aurora plate": 12 * 1450}
        self.assertEqual(self.back_to(10, 21000, 6, 12000, before=[gone]), {**lost, "asset:cash treasury": 91000, "revenue:gain aurora plate pilot-5": 8 * 1450 - 12000})
        self.assertEqual(self.back_to(10, 21000, 8, 16000, before=[gone]), {**lost, "asset:cash treasury": 95000, "revenue:gain aurora plate pilot-5": 8 * 1450 - 16000})
        mined = event("own", "gain", 1, {"how": "mined", "goods": [goods("plate", 10, None)]}, {"place": "aurora"})
        found = balances(self.book([START, mined, self.plates("b", "buy", 2, 10, 8000), self.plates("s", "sell", 4, 10, 9000)]))
        self.assertEqual(found, {"cr equity:opening": -100000, "cr asset:cash treasury": 101000, "cr revenue:gain aurora plate pilot-5": -1000, "item:plate in:mined aurora": -10,
                                 "item:plate held:free aurora": 10, "unpriced:plate in:mined aurora": -10, "unpriced:plate held:free aurora": 10})

    def test_the_fee_of_goods_that_go_back_is_part_of_the_difference(self):
        dues = lambda fee, *more, **own: {"charges": [{"as": "fee", "amount": str(fee), **own}, *more]}
        cash, other = lambda amount: {**self.OWN, "asset:cash treasury": 100000 + amount}, "expense:other aurora plate pilot-5"
        self.assertEqual(self.back_to(10, 21000, 10, 20000, **dues(300)), {**cash(-1300), "asset:stock aurora plate": 8000, other: 21000 - 20000 + 300})
        part = {"asset:stock aurora plate": 4 * 800, "revenue:goods aurora plate pilot-5": -12000, "expense:goods aurora plate pilot-5": 6 * 800}
        self.assertEqual(self.back_to(4, 8400, 10, 20000, **dues(300, {"as": "tax", "amount": "100"})), {
            **cash(11600 - 400), **part, "expense:fee aurora pilot-5": 300 * 6 // 10, "expense:tax aurora pilot-5": 100 * 6 // 10, other: 8400 - 8000 + 400 * 4 // 10})
        self.assertEqual(self.back_to(4, 8400, 10, 20000, **dues(300, purpose="shop")), {**cash(11300), **part, "expense:fee aurora shop pilot-5": 300, other: 400})
        self.assertEqual(self.back_to(10, 21000, 10, 100, **dues(300)), {**cash(-21200), "asset:stock aurora plate": 8000, other: 21000 - 100 + 300})
        self.assertEqual(self.back_to(10, 21000, 10, 22000, **dues(300)), {**cash(700), "asset:stock aurora plate": 8000, "revenue:gain aurora plate pilot-5": 21000 + 300 - 22000})
        fees = balances(self.book([START, self.PLATES, self.plates("b", "buy", 2, 10, 21000), self.plates("s", "sell", 3, 10, 20000, **dues(10000)), self.gift("g", 4, 10)],
                                  quotes=[quote("plate", 800, at=4)], parties=self.TIES), {"cr"})
        self.assertEqual([fees.get(f"cr {name} pilot-5", 0) for name in ("equity:distributed", "expense:impairment:price aurora plate", "expense:fee aurora")], [8000, 0, 0])

    def test_goods_that_go_back_in_a_swap_cost_what_they_came_for(self):
        swap = lambda units, **more: event("x", "buy", 4, {"goods": [goods("gas", 5)], "give": [goods("plate", units)], **more}, {"place": "aurora", "party": "pilot-5"})
        cash = lambda amount: {"amount": str(amount), **CASH}
        bought = lambda units, paid: [self.PLATES, self.plates("b", "buy", 2, units, paid)]
        self.assertEqual(self.left(*bought(10, 21000), swap(10, by=[cash(1000)])), {**self.OWN, "asset:cash treasury": 78000, "asset:stock aurora plate": 8000, "asset:stock aurora gas": 22000})
        self.assertEqual(self.left(*bought(10, 21000), swap(10, back=[cash(25000)])), {
            **self.OWN, "asset:cash treasury": 104000, "asset:stock aurora plate": 8000, "revenue:gain aurora plate pilot-5": 21000 - 25000})
        self.assertEqual(self.left(*bought(4, 8400), swap(10, back=[cash(16200)])), {
            **self.OWN, "asset:cash treasury": 107800, "asset:stock aurora plate": 4 * 800, "revenue:gain aurora plate pilot-5": -4 * 300, "revenue:goods aurora plate pilot-5": -6 * 300})
        gas = event("r", "sell", 5, {"goods": [goods("gas", 5, 23000)], "by": [CASH]}, {"place": "aurora", "party": "pilot-5"})
        self.assertEqual(self.left(*bought(10, 21000), swap(10, by=[cash(1000)]), gas), {
            **self.OWN, "asset:cash treasury": 101000, "asset:stock aurora plate": 8000, "revenue:gain aurora gas pilot-5": 22000 - 23000})

    def test_goods_that_came_without_a_full_price_are_sold(self):
        mined = event("own", "gain", 1, {"how": "mined", "goods": [goods("plate", 5, None)]}, {"place": "aurora"})
        swap = event("x", "buy", 2, {"goods": [goods("gas", 10)], "give": [goods("plate", 10)]}, {"place": "aurora", "party": "pilot-5"})
        gone = event("s", "sell", 4, {"goods": [goods("gas", 10, 2000)], "by": [CASH]}, {"place": "aurora", "party": "pilot-5"})
        sale = {"asset:cash treasury": 101500, "revenue:goods aurora gas pilot-5": -2000, "expense:goods aurora gas pilot-5": 500}
        self.assertEqual(self.left(mined, self.plates("b", "buy", 1, 5, 500, "kestrel"), swap, gone), sale)
        self.assertEqual(self.left(self.plates("b", "buy", 1, 10, 500, "kestrel"), swap, gone), {"asset:cash treasury": 101500, "revenue:gain aurora gas pilot-5": 500 - 2000})

    def test_borrowed_goods_go_back_as_unknown_as_their_shelf(self):
        mined = event("own", "gain", 1, {"how": "mined", "goods": [goods("plate", 10, None)]}, {"place": "aurora"})
        used = event("u", "use", 3, {"goods": [goods("plate", 12)], "into": [{"as": "supplies"}]}, {"place": "aurora"})
        rows = [mined, self.back("l", 2, 10, 8000), used, self.gift("g", 4, 6)]
        self.assertEqual(self.left(*rows), {"asset:cash treasury": 100000, "equity:contributed pilot-5": 4800 - 8000, "expense:supplies aurora plate": 12 * 400, "revenue:gain aurora plate pilot-5": 8 * 400 - 6 * 800})
        self.assertEqual(balances(self.book([START, *rows], parties=self.TIES), {"unpriced:plate"}), {
            "unpriced:plate in:mined aurora": -10, "unpriced:plate out:used aurora": 6, "unpriced:plate in:given aurora pilot-5": 2, "unpriced:plate held:free aurora": 2})

    def test_goods_given_back_to_their_seller_were_given_at_their_price(self):
        rows, stays = [self.PLATES, self.plates("b", "buy", 2, 10, 21000)], {**self.OWN, "asset:cash treasury": 79000, "asset:stock aurora plate": 8000}
        low = {"quotes": [quote("plate", 100, at=4)]}
        self.assertEqual(self.left(*rows, self.gift("g", 4, 10), **low), {**stays, "equity:distributed pilot-5": 21000})
        self.assertEqual(self.left(self.PLATES, self.plates("b", "buy", 2, 10, 21000, "vega"), self.gift("g", 4, 10, "vega", "aid"), **low), {**stays, "expense:aid aurora plate vega": 21000})
        self.assertEqual(self.left(*rows, self.gift("g", 4, 15), **low), {
            **stays, "asset:stock aurora plate": 5 * 800, "equity:distributed pilot-5": 21000 + 5 * 100, "expense:impairment:price aurora plate pilot-5": 5 * 700})
        paid_in = event("in", "collect", 1, {"from": [{"as": "contributed", "amount": "20000"}], "to": [CASH]}, {"party": "pilot-5"})
        self.assertEqual(self.left(paid_in, *rows, self.gift("g", 4, 10)), {**stays, "asset:cash treasury": 99000, "equity:distributed pilot-5": 21000 - 20000})
        self.assertEqual(self.left(*rows, self.gift("g", 4, 10), self.back("j", 5, 10, 21000)), {
            **self.OWN, "equity:contributed pilot-5": -21000, "equity:distributed pilot-5": 21000, "asset:cash treasury": 79000, "asset:stock aurora plate": 8000 + 21000})

    def test_one_of_a_kind_goes_back_for_another(self):
        ships = [self.SHIP, self.ship("b", "buy", 2, 50000, "ship-2", item="hauler")]
        plant = lambda lot: f"asset:plant aurora hauler {lot}"
        self.assertEqual(self.left(*ships, self.ship("s", "sell", 4, 50000, "ship-1")), {"asset:cash treasury": 100000, plant("ship-2"): 8000})
        self.assertEqual(self.left(*ships, self.ship("s", "sell", 4, 49000, "ship-1")), {"asset:cash treasury": 99000, plant("ship-2"): 8000, "expense:other aurora hauler ship-1 pilot-5": 1000})
        self.assertEqual(self.left(*ships, self.ship("s", "sell", 4, 50000, "ship-1", "kestrel")), {
            "asset:cash treasury": 100000, plant("ship-2"): 50000, "revenue:gain aurora hauler ship-1 kestrel": 8000 - 50000})
        third = self.ship("c", "buy", 1, 30000, "ship-3", item="hauler")
        self.assertEqual(self.left(*ships, third, self.ship("s", "sell", 4, 51000, "ship-2")), {
            "asset:cash treasury": 71000, plant("ship-1"): 8000, plant("ship-3"): 30000, "revenue:gain aurora hauler ship-2 pilot-5": -1000})
        self.assertEqual(self.left(*ships, third, self.ship("s", "sell", 4, 32000, "ship-1")), {
            "asset:cash treasury": 52000, plant("ship-2"): 50000, plant("ship-3"): 8000, "revenue:gain aurora hauler ship-1 pilot-5": -2000})
        raid = event("l", "lose", 3, {"cause": "raid", "plant": [{"lot": "ship-2"}]}, {"place": "aurora"})
        self.assertEqual(self.left(*ships, raid, self.ship("s", "sell", 4, 50000, "ship-1")), {
            "asset:cash treasury": 100000, "expense:loss:raid aurora hauler ship-2": 50000, "revenue:gain aurora hauler ship-1 pilot-5": 8000 - 50000})
        away = event("g", "close", 4, {"into": [{"as": "distributed"}]}, {"lot": "ship-1", "party": "pilot-5"})
        self.assertEqual(self.left(*ships, away, quotes=[quote("hauler", 100, at=4)]), {"asset:cash treasury": 50000, plant("ship-2"): 8000, "equity:distributed pilot-5": 50000})
        swap = event("x", "buy", 4, {"goods": [goods("gas", 5)], "give": [{"lot": "ship-1"}]}, {"place": "aurora", "party": "pilot-5"})
        self.assertEqual(self.left(*ships, swap), {"asset:cash treasury": 50000, plant("ship-2"): 8000, "asset:stock aurora gas": 50000})
        permit = lambda name, time, amount, lot, party: event(name, "begin", time, {"as": "right", "cash": [{"place": "treasury", "amount": str(amount)}]}, {"lot": lot, "item": "permit", "party": party})
        paid = event("b", "pay", 2, {"from": [{**CASH, "amount": "9500"}], "to": [{"as": "right", "lot": "permit-2"}]}, {"item": "permit", "party": "vega"})
        sold = event("s", "sell", 4, {"plant": [{"lot": "permit-1", "amount": "9000"}], "by": [CASH]}, {"party": "vega"})
        for second in (paid, permit("b", 2, 9500, "permit-2", "vega")):
            left = {"asset:cash treasury": 100000 - 6000 - 9500 + 9000, "asset:right permit-2 vega": 6000}
            self.assertEqual(self.left(permit("p", 1, 6000, "permit-1", "guild"), second, sold), {**left, "expense:other permit permit-1 vega": 500})
            own, other = permit("p", 1, 6000, "permit-1", "guild"), {**second, "at": {**second["at"], "place": "borealis"}}
            self.assertEqual(self.left({**own, "at": {**own["at"], "place": "aurora"}}, other, sold), {**left, "expense:other aurora permit permit-1 vega": 500})

    def test_a_name_does_not_decide_what_goes_back(self):
        data = {"buy": {"goods": [goods("plate", 10, 21000)], "by": [CASH]}, "back": {"goods": [goods("plate", 10, 20000)], "by": [CASH]},
                "sell": {"goods": [goods("plate", 4, 4000)], "by": [CASH]}, "use": {"goods": [goods("plate", 2)], "into": [{"as": "upkeep"}]}}
        for names in permutations("abcd"):
            rows = [event(name, "sell" if word == "back" else word, 2, data[word], {"place": "aurora", **({} if word == "use" else {"party": "kestrel" if word == "sell" else "pilot-5"})})
                    for name, word in zip(names, data)]
            with self.subTest(names=names):
                self.assertEqual(self.left(self.PLATES, *rows), {
                    **self.OWN, "asset:cash treasury": 103000, "asset:stock aurora plate": 4 * 800, "expense:other aurora plate pilot-5": 1000,
                    "revenue:goods aurora plate kestrel": -4000, "expense:goods aurora plate kestrel": 4 * 800, "expense:upkeep aurora plate": 2 * 800})
        sells = lambda name, units, amount: self.plates(name, "sell", 2, units, amount)
        for first, second in (("s", "t"), ("t", "s")):
            left = self.left(self.PLATES, self.plates("b", "buy", 2, 10, 21000), sells(first, 6, 12000), sells(second, 8, 16000))
            self.assertEqual(left, {**self.OWN, "asset:cash treasury": 107000, "asset:stock aurora plate": 6 * 800, "expense:other aurora plate pilot-5": 1000,
                                    "revenue:goods aurora plate pilot-5": -8000, "expense:goods aurora plate pilot-5": 4 * 800})

    def test_of_deals_of_one_moment_the_smallest_name_is_first(self):
        other, sells = "expense:other aurora plate pilot-5", lambda name, units, amount: self.plates(name, "sell", 4, units, amount)
        for dear, cheap, price, lost in (("s", "t", 4000, 6 * 100 + 4 * 1100), ("t", "s", 8000, 8 * 1100 + 2 * 100)):
            with self.subTest(first="dear" if dear < cheap else "cheap"):
                self.assertEqual(self.left(self.PLATES, self.plates("b", "buy", 2, 10, 21000), sells(dear, 6, 12000), sells(cheap, 8, 8000)), {
                    **self.OWN, "asset:cash treasury": 99000, "asset:stock aurora plate": 6 * 800, other: lost, "revenue:goods aurora plate pilot-5": -price, "expense:goods aurora plate pilot-5": 4 * 800})
        at = {"place": "aurora", "party": "pilot-5"}
        bid = event("z", "begin", 2, {"as": "bid", "cash": [{"place": "treasury", "amount": "500"}]}, {**at, "lot": "bid-1"})
        filled = lambda name: event(name, "buy", 2, {"goods": [goods("plate", 5, 500)], "by": [{"as": "escrow", "lot": "bid-1", "amount": "500"}]}, at)
        for name, result in (("b", {"revenue:gain aurora plate pilot-5": 500 - 800}), ("d", {other: 1000 - 800})):
            with self.subTest(order=name):
                rows = [self.PLATES, bid, filled(name), self.plates("c", "buy", 2, 5, 1000), sells("s", 5, 800)]
                self.assertEqual([entry["id"] for entry in self.book([START, *rows], parties=self.TIES)][2:5], ["c", "z", name])
                self.assertEqual(self.left(*rows), {**self.OWN, "asset:cash treasury": 99300, "asset:stock aurora plate": 8000 + (1000 if name == "b" else 500), **result})

    def test_a_purchase_may_name_a_sale_whose_goods_had_gone_back(self):
        other = "expense:other aurora plate pilot-5"
        story = lambda units, paid, back, price: [self.PLATES, self.plates("b", "buy", 2, units, paid), self.plates("s", "sell", 3, 10, 20000),
                                                  event("r", "buy", 4, {"goods": [goods("plate", back, price, of="s")], "by": [CASH]}, {"place": "aurora", "party": "pilot-5"})]
        self.assertEqual(self.left(*story(10, 21000, 4, 9000)), {**self.OWN, "asset:cash treasury": 90000, "asset:stock aurora plate": 8000 + 9000, other: 1000})
        self.assertEqual(self.left(*story(4, 8400, 8, 17600)), {**self.OWN, "asset:cash treasury": 94000, "asset:stock aurora plate": 10 * 800 + 2 * 2200, other: (8400 - 8000) + 6 * (2200 - 2000)})
        found = event("r", "gain", 4, {"how": "recovered", "goods": [goods("plate", 4, of="s")]}, {"place": "aurora"})
        self.refuse([START, *story(10, 21000, 4, 9000)[:3], found], "s sold or gave these goods", parties=self.TIES)
        wrong = event("r", "buy", 4, {"goods": [goods("plate", 4, 9000, of="s")], "by": [CASH]}, {"place": "aurora", "party": "vega"})
        self.refuse([START, *story(10, 21000, 4, 9000)[:3], wrong], "s went to pilot-5, not to vega", parties=self.TIES)

    def test_what_has_a_number_comes_back_for_itself_first(self):
        sold = [self.SHIP, self.ship("g", "buy", 1, 50000, "ship-2", "guests", item="hauler"), self.ship("s", "sell", 2, 9000, "ship-1"), self.ship("t", "sell", 3, 51000, "ship-2")]
        plant, gain, other = (lambda lot, word=word, end=end: f"{word} aurora hauler {lot}{end}" for word, end in (("asset:plant", ""), ("revenue:gain", " pilot-5"), ("expense:other", " pilot-5")))
        for lot, price, cost, stays in (("ship-2", 51500, 50000, "ship-1"), ("ship-1", 9500, 8000, "ship-2"), ("ship-3", 9500, 8000, "ship-2")):
            with self.subTest(lot=lot):
                self.assertEqual(self.left(*sold, self.ship("b", "buy", 4, price, lot, item="hauler")), {
                    "asset:cash treasury": 110000 - price, plant(lot): cost, gain(stays): -1000, other(lot): 500})
        permit = lambda name, time, amount, lot, party="guild": event(name, "begin", time, {"as": "right", "cash": [{"place": "treasury", "amount": str(amount)}]}, {"lot": lot, "item": "permit", "party": party})
        sale = lambda name, time, lot: event(name, "sell", time, {"plant": [{"lot": lot, "amount": "9000"}], "by": [CASH]}, {"party": "vega"})
        rights = [permit("p", 1, 6000, "permit-1"), permit("q", 1, 7000, "permit-2"), sale("s", 2, "permit-1"), sale("t", 3, "permit-2")]
        paid = event("b", "pay", 4, {"from": [{**CASH, "amount": "9500"}], "to": [{"as": "right", "lot": "permit-2"}]}, {"item": "permit", "party": "vega"})
        for again in (permit("b", 4, 9500, "permit-2", "vega"), paid):
            self.assertEqual(self.left(*rights, again), {
                "asset:cash treasury": 95500, "asset:right permit-2 vega": 7000, "revenue:gain permit permit-1 vega": -3000, "expense:other permit permit-2 vega": 500})

    def test_a_return_that_waits_takes_what_lies_on_its_shelf(self):
        job = event("j", "begin", 3, {"as": "job", "goods": [goods("plate", 12)], "from": {"place": "aurora"}}, {"lot": "job-1", "place": "aurora"})
        for first, second in (("s", "t"), ("t", "s")):
            used = event(first, "use", 4, {"goods": [goods("plate", 12)], "from": {"lot": "job-1"}}, {"lot": "job-1"})
            for sales in ([self.plates(second, "sell", 4, 10, 20000)], [self.plates(second, "sell", 4, 5, 10000), self.plates("u", "sell", 4, 5, 10000)]):
                with self.subTest(used=first, sales=len(sales)):
                    entries = self.book([START, self.PLATES, self.plates("b", "buy", 2, 10, 21000), job, used, *sales], parties=self.TIES)
                    self.assertEqual(balances(entries, {"cr", "item:plate", "unpriced:plate"}), {
                        "cr equity:opening": -100000, "cr equity:contributed pilot-6": -8000, "cr asset:cash treasury": 99000, "cr asset:wip aurora job-1": 8000, "cr expense:other aurora plate pilot-5": 1000,
                        "item:plate in:given aurora pilot-6": -10, "item:plate in:found aurora": -2, "item:plate held:job aurora job-1": 12,
                        "unpriced:plate in:found aurora": -2, "unpriced:plate in:bought aurora pilot-5": 2})

    def test_a_module_goes_back_to_its_seller_with_the_ship_it_is_in(self):
        laser = lambda lot: event("l", "buy", 3, {"goods": [goods("laser", 1, 3000)], "to": {"lot": lot}, "by": [CASH]}, {"place": "aurora", "party": "pilot-5"})
        entries = self.book([START, self.SHIP, laser("ship-1"), self.ship("s", "sell", 4, 5500, "ship-1")], parties=self.TIES)
        self.assertEqual(balances(entries), {
            "cr equity:opening": -108000, "cr asset:cash treasury": 102500, "cr expense:impairment:disposal aurora hauler ship-1 pilot-5": 8000 - 4000, "cr expense:other aurora hauler ship-1 pilot-5": 3000 - 1500,
            "item:hauler in:opening aurora": -1, "item:hauler out:sold aurora ship-1 pilot-5": 1, "item:laser in:bought aurora pilot-5": -1, "item:laser in:bought aurora ship-1 pilot-5": 1})
        bought = self.ship("b", "buy", 2, 50000, "ship-2", item="hauler")
        self.assertEqual(self.left(self.SHIP, bought, laser("ship-2"), self.ship("s", "sell", 4, 52000, "ship-2")), {
            "asset:cash treasury": 99000, "asset:plant aurora hauler ship-1": 8000, "expense:other aurora hauler ship-2 pilot-5": 1000})

    def test_what_goes_back_to_strangers_at_another_place_is_sold(self):
        bought = event("b", "buy", 2, {"goods": [goods("plate", 10, 21000)], "by": [CASH]}, {"place": "aurora", "party": "vega"})
        moved = event("m", "move", 3, {"goods": [goods("plate", 10)], "from": {"place": "aurora"}, "to": {"place": "borealis"}})
        sold = lambda place: event("s", "sell", 4, {"goods": [goods("plate", 10, 20000)], "by": [CASH]}, {"place": place, "party": "vega"})
        flown = event("m", "move", 3, {"plant": [{"lot": "ship-2"}], "to": {"place": "borealis"}})
        ship, away = self.ship("b", "buy", 2, 50000, "ship-2", "vega", item="hauler"), self.ship("s", "sell", 4, 49000, "ship-2", "vega")
        cash = {"asset:cash treasury": 99000}
        for kind, lost, fell in (("independent", {"revenue:goods borealis plate vega": -20000, "expense:goods borealis plate vega": 21000}, "impairment:disposal"),
                                 ("related", {"expense:other borealis plate vega": 1000}, "other")):
            ties = {"parties": [{"id": "vega", "kind": kind}]}
            with self.subTest(kind=kind):
                self.assertEqual(self.left(bought, sold("aurora"), **ties), {**cash, "expense:other aurora plate vega": 1000})
                self.assertEqual(self.left(bought, moved, sold("borealis"), **ties), {**cash, **lost})
                self.assertEqual(self.left(self.SHIP, ship, away, **ties), {**cash, "asset:plant aurora hauler ship-1": 8000, "expense:other aurora hauler ship-2 vega": 1000})
                self.assertEqual(self.left(self.SHIP, ship, flown, away, **ties), {**cash, "asset:plant aurora hauler ship-1": 8000, f"expense:{fell} borealis hauler ship-2 vega": 1000})

    def test_goods_that_go_back_out_of_a_trip_use_the_cost_of_the_trip(self):
        story = lambda units: [self.PLATES, self.plates("b", "buy", 2, 10, 21000),
                               event("t", "begin", 3, {"as": "run", "goods": [goods("plate", units)], "from": {"place": "aurora"}}, {"lot": "haul-1", "place": "aurora"}),
                               event("s", "sell", 4, {"goods": [goods("plate", 10, 20000)], "from": {"lot": "haul-1"}, "by": [CASH]}, {"place": "aurora", "party": "pilot-5"})]
        cash = {**self.OWN, "asset:cash treasury": 99000}
        self.assertEqual(self.left(*story(20)), {**cash, "asset:stock aurora plate haul-1": 29000 - 21000, "expense:other aurora plate pilot-5": 21000 - 20000})
        self.assertEqual(self.left(*story(10)), {**cash, "asset:stock aurora plate": 14500, "revenue:gain aurora plate pilot-5": 14500 - 20000})

    def test_a_purchase_that_is_known_late_makes_a_sale_a_return(self):
        late = event("b", "buy", 2, {"goods": [goods("plate", 10, 21000)], "by": [CASH]}, {"place": "aurora", "party": "pilot-5"}, known=9)
        entries = self.book([START, self.PLATES, self.plates("s", "sell", 4, 10, 20000), late], parties=self.TIES)
        known = [entry for entry in entries if entry["admittedMs"] != "9"]
        self.assertEqual(balances(known, {"cr"}), {"cr equity:opening": -100000, "cr equity:contributed pilot-6": -8000, "cr asset:cash treasury": 120000,
                                                   "cr revenue:goods aurora plate pilot-5": -20000, "cr expense:goods aurora plate pilot-5": 8000})
        self.assertEqual(balances(entries, {"cr"}), {"cr equity:opening": -100000, "cr equity:contributed pilot-6": -8000, "cr asset:cash treasury": 99000,
                                                     "cr asset:stock aurora plate": 8000, "cr expense:other aurora plate pilot-5": 1000})
        self.assertEqual({entry["corrects"]: entry["evidence"] for entry in entries if entry["corrects"]}, {"s": behind("b")})

    def test_goods_on_board_are_sold_where_the_event_says(self):
        trip = event("t", "begin", 1, {"as": "run", "goods": [goods("plate", 10)], "from": {"place": "aurora"}}, {"lot": "haul-1", "place": "aurora"})
        sold = event("s", "sell", 2, {"goods": [goods("plate", 10, 10000)], "from": {"lot": "haul-1"}, "by": [CASH]}, {"place": "borealis", "party": "vega"})
        back = lambda place: event("b", "buy", 4, {"goods": [goods("plate", 10, 10500)], "by": [CASH]}, {"place": place, "party": "vega"})
        own = {"equity:contributed pilot-6": -8000, "asset:cash treasury": 99500}
        self.assertEqual(self.left(self.PLATES, trip, sold, back("borealis")), {**own, "asset:stock borealis plate": 8000, "expense:other borealis plate vega": 500})
        self.assertEqual(self.left(self.PLATES, trip, sold, back("aurora")), {
            **own, "asset:stock aurora plate": 10500, "revenue:goods borealis plate vega": -10000, "expense:goods borealis plate vega": 8000})

    def test_a_gift_that_comes_back_was_not_given(self):
        own = {"asset:cash treasury": 100000, "equity:contributed pilot-6": -8000}
        self.assertEqual(self.left(self.PLATES, self.gift("g", 2, 10), self.back("j", 4, 10)), {**own, "asset:stock aurora plate": 8000})
        self.assertEqual(self.left(self.PLATES, self.gift("g", 2, 10), self.back("j", 4, 5)), {**own, "asset:stock aurora plate": 4000, "equity:distributed pilot-5": 4000})
        self.assertEqual(self.left(self.PLATES, self.gift("g", 2, 10, "vega", "aid"), self.back("j", 4, 10, how="given", party="vega")), {**own, "asset:stock aurora plate": 8000})
        self.assertEqual(self.left(self.PLATES, self.gift("g", 2, 10), self.plates("b", "buy", 4, 10, 300)), {
            **own, "asset:cash treasury": 99700, "asset:stock aurora plate": 8000, "expense:other aurora plate pilot-5": 300})
        ship = event("g", "close", 2, {"into": [{"as": "distributed"}]}, {"lot": "ship-1", "party": "pilot-5"})
        self.assertEqual(self.left(self.SHIP, ship, self.ship("b", "buy", 4, 300, "ship-2", item="hauler")), {
            "asset:cash treasury": 99700, "asset:plant aurora hauler ship-2": 8000, "expense:other aurora hauler ship-2 pilot-5": 300})

    def test_the_money_of_a_swap_is_shared_like_any_other(self):
        swap = lambda lamps, plates, back: event("s", "buy", 2, {
            "goods": [goods("ore", 1)], "give": [goods("lamp", lamps), goods("plate", plates)], "back": [{**CASH, "amount": str(back)}]}, {"place": "aurora", "party": "vega"})
        own = event("own", "gain", 1, {"how": "contributed", "goods": [goods("lamp", 10, 2000), goods("plate", 10, 6000)]}, {"place": "aurora", "party": "pilot-6"})
        mined = event("own", "gain", 1, {"how": "mined", "goods": [goods("lamp", 3, None), goods("plate", 1, None)]}, {"place": "aurora"})
        for first, given, more, quotes, lamps, plates in ((own, (10, 10), 8000 + 5000, [], 2500, 2500), (own, (10, 10), 8000 + 4500, [quote("lamp", 300, 10)], 1500, 3000),
                                                          (own, (10, 10), 8000 + 18000, [quote("lamp", 300, 10)], 6000, 12000),
                                                          (mined, (3, 1), 4000, [], 3000, 1000), (mined, (3, 1), 4000, [quote("plate", 5000, 1)], 0, 4000)):
            found = self.left(first, swap(*given, more), quotes=quotes)
            self.assertEqual([found.pop("asset:cash treasury"), found.pop("equity:contributed pilot-6", 0)], [100000 + more, -8000 if first is own else 0])
            self.assertEqual(found, {f"revenue:goods aurora {item} vega": -money for item, money in (("lamp", lamps), ("plate", plates)) if money})

    def test_a_swap_with_credits_comes_back_at_the_price_of_the_credits(self):
        swap = lambda back: event("s", "buy", 2, {"goods": [goods("ore", 1)], "give": [goods("plate", 10)], "back": [{**CASH, "amount": str(back)}]}, {"place": "aurora", "party": "pilot-5"})
        own = {"equity:contributed pilot-6": -8000, "asset:stock aurora plate": 8000}
        self.assertEqual(self.left(self.PLATES, swap(49900)), {"equity:contributed pilot-6": -8000, "asset:cash treasury": 149900, "revenue:goods aurora plate pilot-5": -41900})
        self.assertEqual(self.left(self.PLATES, swap(49900), self.plates("b", "buy", 4, 10, 50000)), {**own, "asset:cash treasury": 99900, "expense:other aurora plate pilot-5": 100})
        self.assertEqual(self.left(self.PLATES, swap(8000), self.plates("b", "buy", 4, 10, 50000)), {**own, "asset:cash treasury": 58000, "asset:stock aurora plate": 50000})

    def test_a_fee_and_a_price_are_shared_as_one_amount(self):
        shelf = event("own", "gain", 1, {"how": "contributed", "goods": [goods("plate", 1, 80)]}, {"place": "aurora", "party": "pilot-6"})
        rows = [shelf, self.plates("s", "sell", 2, 1, 100, "vega"), self.plates("b", "buy", 4, 2, 101, "vega", charges=[{"as": "fee", "amount": "1"}])]
        self.assertEqual(self.left(*rows), {"equity:contributed pilot-6": -80, "asset:cash treasury": 99998, "asset:stock aurora plate": 80 + 51, "revenue:gain aurora plate vega": -(100 - 51)})

    def test_a_cost_and_its_write_down_are_shared_as_one_amount(self):
        own = event("own", "gain", 1, {"how": "contributed", "goods": [goods("plate", 3, 100)]}, {"place": "aurora", "party": "pilot-6"})
        less = event("i", "impair", 2, {"cause": "price", "goods": [goods("plate", 3, 50)]}, {"place": "aurora"})
        self.assertEqual(self.left(own, less, self.plates("s", "sell", 3, 1, 40, "vega")), {
            "equity:contributed pilot-6": -100, "asset:cash treasury": 100040, "revenue:goods aurora plate vega": -40, "expense:impairment:price aurora plate": 50,
            "expense:goods aurora plate vega": 17, "asset:stock aurora plate": 100 - 17 - 17, "asset:writedown aurora plate": -50 + 17})

    def test_what_a_gift_would_have_brought_is_what_the_friend_got(self):
        own, bids = {"asset:cash treasury": 100000, "equity:contributed pilot-6": -8000}, lambda price, depth: {"quotes": [quote("plate", price, depth)]}
        given = lambda **policy: self.left(self.PLATES, self.gift("g", 2, 10), **policy)
        self.assertEqual(given(), {**own, "equity:distributed pilot-5": 8000})
        self.assertEqual(given(**bids(100, 10)), {**own, "equity:distributed pilot-5": 1000, "expense:impairment:price aurora plate pilot-5": 7000})
        self.assertEqual(given(**bids(100, 4)), {**own, "equity:distributed pilot-5": 400 + 4800, "expense:impairment:price aurora plate pilot-5": 3200 - 400})
        self.assertEqual(given(**bids(900, 10)), {**own, "equity:distributed pilot-5": 8000})
        asked = lambda price: given(quotes=[quote("plate", 100, 10), quote("plate", price, 10, side="ask")])["equity:distributed pilot-5"]
        self.assertEqual([asked(200), asked(201)], [1000, 8000])
        for price, parts in ((100, [("equity:distributed", "400", "estimated"), ("equity:distributed", "4800", "allocated"), ("expense:impairment", "2800", "estimated")]),
                             (900, [("equity:distributed", "3200", "estimated"), ("equity:distributed", "4800", "allocated")])):
            entry = self.book([START, self.PLATES, self.gift("g", 2, 10)], parties=self.TIES, **bids(price, 4))[-1]
            self.assertEqual([(code(move["to"]), move["amount"], move["basis"]) for move in entry["moves"] if move["unit"] == "cr"], parts)
        self.assertEqual(self.left(self.PLATES, self.gift("g", 2, 10, "vega", "aid"), **bids(100, 10)), {**own, "expense:aid aurora plate vega": 8000})
        away = event("g", "close", 2, {"into": [{"as": "distributed"}]}, {"lot": "ship-1", "party": "pilot-5"})
        self.assertEqual(self.left(self.SHIP, away, quotes=[quote("hauler", 500, 1)]), {
            "asset:cash treasury": 100000, "equity:distributed pilot-5": 500, "expense:impairment:price aurora hauler ship-1 pilot-5": 7500})

    def test_a_bid_serves_each_of_its_units_once(self):
        many = event("own", "gain", 1, {"how": "contributed", "goods": [goods("plate", 20, 16000)]}, {"place": "aurora", "party": "pilot-6"})
        first, second, bid = self.gift("a", 2, 10), self.gift("b", 3, 10), quote("plate", 100, 15)

        def given(*rows, bids=(bid,)):
            left = self.left(many, *rows, quotes=list(bids))
            return [left["equity:distributed pilot-5"], left["expense:impairment:price aurora plate pilot-5"]]

        tested, short = [1000, 7000], [500 + 4000, 4000 - 500]
        both = [a + b for a, b in zip(tested, short)]
        self.assertEqual([given(first), given(first, second), given(self.gift("a", 2, 20)), given(second, self.gift("a", 3, 10))], [tested, both, both, both])
        self.assertEqual(given(first, second, bids=[bid, {**bid, "atMs": "3"}]), [2000, 14000])
        self.assertEqual(given(first, second, bids=[bid, quote("plate", 100, 3)]), [1000 + 800 + 1600, 7000 + 6400 - 800])
        self.assertEqual(given(self.gift("a", 2, 10, "vega", "aid"), second), tested)
        home, third = self.back("home", 3, 10), self.gift("c", 4, 10)
        self.assertEqual(given(first, home, third), tested)
        self.assertEqual(given(self.gift("a", 2, 20), home), tested)
        self.assertEqual(given(self.gift("a", 2, 20), home, third), both)
        self.assertEqual(given(self.gift("a", 2, 20), self.back("home", 3, 4)), [15 * 100 + 1 * 800, 15 * (800 - 100)])
        entries = self.book([START, many, second, {**first, "admittedMs": "9"}, event("no", "void", 2, {}, known=12, revision=2, corrects="a")], parties=self.TIES, quotes=[bid])
        self.assertEqual([(entry["id"], entry["evidence"]) for entry in entries][2:], [("b", ["receipt-b"]), ("a", ["receipt-a"]), ("b/r2", ["a", "receipt-a"]), ("no", ["receipt-no"]), ("b/r3", ["no", "receipt-no"])])
        held = lambda until: [balances([entry for entry in entries if int(entry["admittedMs"]) <= until]).get(f"cr {name}", 0) for name in ("equity:distributed pilot-5", "expense:impairment:price aurora plate pilot-5")]
        self.assertEqual([held(8), held(9), held(12)], [tested, both, tested])
        fee = lambda time: event("a0", "spend", time, {"by": [{**CASH, "amount": "100"}], "into": [{"as": "fee"}]}, known=9)
        self.assertEqual(given(first, second, fee(3)), both)
        self.assertEqual(given(self.gift("a", 2, 20), home, self.back("home-2", 4, 10), self.gift("c", 5, 20)), both)
        own = event("own", "gain", 1, {"how": "contributed", "goods": [goods("plate", 10, 8000, place=place) for place in ("aurora", "quarry")]}, {"party": "pilot-6"})
        far = {**first, "at": {**first["at"], "place": "quarry"}, "admittedMs": "9"}
        entries = self.book([START, own, second, far, fee(2)], parties=self.TIES, quotes=[bid])
        self.assertEqual([(entry["id"], entry["evidence"]) for entry in entries][3:], [("a", ["receipt-a"]), ("a0", ["receipt-a0"]), ("b/r2", ["a", "receipt-a"])])

    def test_only_what_is_given_uses_a_bid(self):
        ship = lambda name: {"lot": name, "item": "hauler", "place": "aurora", "amount": "8000"}
        ends = lambda name, time, word, **who: event(name, "close", time, {"into": [{"as": word}]}, {"lot": name, **who})
        left = self.left(event("own", "open", 0, {"plant": [ship("ship-1"), ship("ship-2")]}), ends("ship-1", 2, "disposal"), ends("ship-2", 3, "distributed", party="pilot-5"), quotes=[quote("hauler", 500, 1)])
        self.assertEqual([left["equity:distributed pilot-5"], left["expense:impairment:price aurora hauler ship-2 pilot-5"]], [500, 7500])

    def test_what_stays_of_a_gift_is_as_sure_as_a_gift_of_its_own(self):
        many = event("own", "gain", 1, {"how": "contributed", "goods": [goods("plate", 20, 16000)]}, {"place": "aurora", "party": "pilot-6"})

        def told(*rows):
            total = defaultdict(int)
            for entry in self.book([START, many, *rows], parties=self.TIES, quotes=[quote("plate", 100, 15)]):
                for move in entry["moves"] if entry["id"].split("/")[0] == "a" else []:
                    for end, sign in ((move["to"], 1), (move["from"], -1)):
                        total[code(end), move["basis"]] += sign * int(move["amount"]) if move["unit"] == "cr" else 0
            return {key: amount for key, amount in total.items() if amount and key[0] != "asset:stock"}

        friend, loss = "equity:distributed", ("expense:impairment", "estimated")
        self.assertEqual(told(self.gift("a", 2, 20)), {(friend, "estimated"): 1500, (friend, "allocated"): 4000, loss: 10500})
        self.assertEqual(told(self.gift("a", 2, 20), self.back("home", 3, 10)), {(friend, "estimated"): 1000, loss: 7000})
        self.assertEqual(told(self.gift("a", 2, 10)), {(friend, "estimated"): 1000, loss: 7000})

    def test_a_ship_and_its_module_are_tested_one_by_one(self):
        fitted = event("l", "buy", 1, {"goods": [goods("laser", 1, 2000)], "to": {"lot": "ship-1"}, "by": [CASH]}, {"place": "aurora"})
        away = event("g", "close", 3, {"into": [{"as": "distributed"}]}, {"lot": "ship-1", "party": "pilot-5"})
        rows, rules = [self.SHIP, fitted, away], {"quotes": [quote("hauler", 1000, 1)]}
        given = lambda *more: {key: amount for key, amount in self.left(*rows, *more, **rules).items() if key.endswith("pilot-5")}
        friend, loss = "equity:distributed pilot-5", "expense:impairment:price aurora hauler ship-1 pilot-5"
        self.assertEqual(given(), {friend: 1000 + 2000, loss: 8000 - 1000})
        home = lambda **what: event("home", "gain", 4, {"how": "contributed", **what}, {"place": "aurora", "party": "pilot-5"})
        laser, hull = home(goods=[goods("laser", 1, None)]), home(plant=[{"lot": "ship-2", "item": "hauler", "amount": None}])
        self.assertEqual([given(laser), given(hull)], [{friend: 1000, loss: 7000}, {friend: 2000}])
        told = [entry for entry in self.book([START, *rows, hull], parties=self.TIES, **rules) if entry["id"].startswith("g")][-1]
        self.assertEqual([(cell(told, move["to"]), int(move["amount"]), move["basis"]) for move in told["moves"] if move["unit"] == "cr"],
                         [("asset:plant aurora hauler ship-1", amount, "estimated") for amount in (1000, 7000)])

    def test_a_gift_would_have_paid_what_the_last_sale_there_paid(self):
        gas = [event(f"gas-{place}", "gain", 1, {"how": "mined", "goods": [goods("gas", 9, None)]}, {"place": place}) for place in ("aurora", "quarry")]

        def sale(name, time, place="aurora", amount=2000, **taken):
            charges = [{"as": word, "amount": str(sum_)} for word, sum_ in taken.items()]
            return event(name, "sell", time, {"goods": [goods("gas", 1, amount)], "by": [CASH], **({"charges": charges} if charges else {})}, {"place": place, "party": "kestrel"})

        def given(*rows, quotes=(quote("plate", 100, 10),)):
            left = self.left(self.PLATES, *gas, *rows, self.gift("g", 5, 10), quotes=list(quotes))
            return left.get("equity:distributed pilot-5", 0), left.get("expense:impairment:price aurora plate pilot-5", 0)

        five, none = sale("a", 2, fee=100), sale("b", 3)
        void = event("no", "void", 3, {}, known=9, revision=2, corrects="b")
        for title, rows, wanted in (
                ("nobody has sold there", [], 1000), ("a fee of 5 %", [five], 1000 - 50), ("a tax counts too", [sale("a", 2, fee=100, tax=100)], 1000 - 100),
                ("a sale elsewhere", [sale("a", 2, "quarry", fee=100)], 1000), ("the last sale counts", [five, none], 1000), ("and not the first", [sale("a", 2), sale("b", 3, fee=100)], 1000 - 50),
                ("a sale that never was", [five, none, void], 1000 - 50), ("a sale of the same moment", [sale("a", 5, fee=100)], 1000), ("a later sale", [sale("z", 6, fee=100)], 1000),
                ("the sum is rounded and not each unit", [sale("a", 2, amount=200, fee=1)], 1000 - 5), ("a fee above the price", [sale("a", 2, fee=3000)], 0),
                ("one sale at two places", [event("a", "sell", 2, {"goods": [goods("gas", 1, 1000), goods("gas", 1, 1000, place="quarry")], "by": [CASH], "charges": [{"as": "fee", "amount": "100"}]},
                                                  {"place": "aurora", "party": "kestrel"})], 1000 - 50)):
            with self.subTest(title):
                self.assertEqual(given(*rows), (wanted, 8000 - wanted))
        both = lambda depth: given(five, quotes=[quote("plate", 100, 10), quote("plate", 98, depth, place="borealis")])
        self.assertEqual(both(10), (980, 8000 - 980))
        self.assertEqual(both(5), (490 + 500 - 25, 8000 - 965))
        self.assertEqual(given(sale("a", 2, amount=1000, fee=500), quotes=[quote("plate", 1500, 10)]), (7500, 500))
        away = event("g", "close", 5, {"into": [{"as": "distributed"}]}, {"lot": "ship-1", "party": "pilot-5"})
        left = self.left(self.SHIP, *gas, five, away, quotes=[quote("hauler", 500, 1)])
        self.assertEqual([left["equity:distributed pilot-5"], left["expense:impairment:price aurora hauler ship-1 pilot-5"]], [475, 7525])
        crates = event("crates", "gain", 1, {"how": "contributed", "goods": [goods("crate", 2, 40)]}, {"place": "aurora", "party": "pilot-6"})
        swap = event("w", "buy", 3, {"goods": [goods("ore", 1)], "give": [goods("crate", 2)], "back": [{**CASH, "amount": "50"}]}, {"place": "aurora", "party": "vega"})
        self.assertEqual(given(crates, five, swap), (1000, 7000))

    def test_a_fee_does_not_change_how_one_amount_is_shared(self):
        gas = event("own", "gain", 1, {"how": "mined", "goods": [goods("gas", 1, None)]}, {"place": "aurora"})
        sold = event("a", "sell", 2, {"goods": [goods("gas", 1, 2000)], "by": [CASH], "charges": [{"as": "fee", "amount": "1000"}]}, {"place": "aurora"})
        run = [event("r", "begin", 3, {"as": "run"}, {"lot": "run-1", "place": "aurora"}), event("f", "spend", 3, {"by": [{**CASH, "amount": "48"}], "into": [{"to": "run-1"}]}),
               event("y", "yield", 4, {"goods": [goods("plate", 1, how="mined"), goods("scrap", 1, how="mined")], "to": {"place": "foundry"}, "final": True}, {"lot": "run-1"})]
        left = self.left(gas, sold, *run, quotes=[quote("plate", 60, 1), quote("scrap", 4, 1, place="quarry")])
        self.assertEqual([left["asset:stock foundry plate"], left["asset:stock foundry scrap"]], [45, 3])

    def test_money_for_one_night_was_a_loan(self):
        comes = lambda amount=50000, party="pilot-5", word="contributed", time=2, name="in": event(name, "collect", time, {"from": [{"as": word, "amount": str(amount)}], "to": [CASH]}, {"party": party})
        goes = lambda amount, time=5, party="pilot-5", word="distributed", name="out": event(name, "pay", time, {"from": [{**CASH, "amount": str(amount)}], "to": [{"as": word}]}, {"party": party})
        self.assertEqual(self.left(comes(), goes(50000)), {"asset:cash treasury": 100000})
        self.assertEqual(self.left(comes(), goes(20000)), {"asset:cash treasury": 130000, "equity:contributed pilot-5": -30000})
        self.assertEqual(self.left(comes(), goes(70000)), {"asset:cash treasury": 80000, "equity:distributed pilot-5": 20000})
        self.assertEqual(self.left(comes(), goes(20000), goes(40000, 6, name="more")), {"asset:cash treasury": 90000, "equity:distributed pilot-5": 10000})
        self.assertEqual(self.left(comes(), goes(50000), goes(10000, 6, name="more")), {"asset:cash treasury": 90000, "equity:distributed pilot-5": 10000})
        self.assertEqual(self.left(comes(name="z", time=5), goes(50000)), {"asset:cash treasury": 100000})
        late = lambda time: event("late", "spend", time, {"by": [{**CASH, "amount": "100"}], "into": [{"as": "fee"}]}, known=9)
        self.assertEqual(self.left(comes(), goes(50000), late(4)), {"asset:cash treasury": 99900, "expense:fee": 100})
        self.assertEqual(self.left(comes(), goes(70000), late(1)), {"asset:cash treasury": 79900, "expense:fee": 100, "equity:distributed pilot-5": 20000})
        twice = self.book([START, comes(30000), comes(50000, time=3, name="next"), goes(30000)], parties=self.TIES)
        self.assertEqual([entry["corrects"] for entry in twice if entry["corrects"]], ["in"])
        stays = {"asset:cash treasury": 100000, "equity:contributed pilot-5": -50000}
        self.assertEqual(self.left(comes(), goes(50000, 2 + WEEK)), {"asset:cash treasury": 100000})
        self.assertEqual(self.left(comes(), goes(50000, 3 + WEEK)), {**stays, "equity:distributed pilot-5": 50000})
        self.assertEqual(self.left(comes(), goes(50000, party="pilot-6")), {**stays, "equity:distributed pilot-6": 50000})
        aid = lambda party: event("out", "spend", 5, {"by": [{**CASH, "amount": "50000"}], "into": [{"as": "aid"}]}, {"party": party})
        self.assertEqual(self.left(comes(party="vega", word="support"), aid("vega")), {"asset:cash treasury": 100000})
        self.assertEqual(self.left(comes(party="unknown"), aid("unknown")), {"asset:cash treasury": 100000, "equity:contributed unknown": -50000, "expense:aid unknown": 50000})
        entries = self.book([START, comes(), goes(50000)], parties=self.TIES)
        self.assertEqual([(entry["id"], entry["corrects"], [(code(move["from"]), code(move["to"]), move["amount"]) for move in entry["moves"]]) for entry in entries[1:]], [
            ("in", None, [("equity:contributed", "asset:cash", "50000")]),
            ("in/r2", "in", [("asset:cash", "equity:contributed", "50000"), ("liability:borrowed", "asset:cash", "50000")]),
            ("out", None, [("asset:cash", "liability:borrowed", "50000")])])
        self.assertEqual(balances([entry for entry in entries if int(entry["effectiveMs"]) < 5], {"cr"}), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 150000, "cr liability:borrowed pilot-5": -50000})
        undone = self.book([START, comes(), goes(50000), event("no", "void", 5, {}, known=9, revision=2, corrects="out")], parties=self.TIES)
        self.assertEqual({key: amount for key, amount in balances(undone).items()}, {"cr equity:opening": -100000, "cr asset:cash treasury": 150000, "cr equity:contributed pilot-5": -50000})

    def test_goods_and_ships_that_go_back_were_lent(self):
        cash, lent = {"asset:cash treasury": 100000}, self.back("in", 2, 10, 8000)
        self.assertEqual(self.left(lent, self.gift("out", 4, 10)), cash)
        self.assertEqual(self.left(lent, self.gift("out", 4, 4)), {**cash, "asset:stock aurora plate": 4800, "equity:contributed pilot-5": -4800})
        dear = event("own", "gain", 1, {"how": "contributed", "goods": [goods("plate", 10, 12000)]}, {"place": "aurora", "party": "pilot-6"})
        self.assertEqual(self.left(dear, lent, self.gift("out", 4, 10)), {**cash, "equity:contributed pilot-6": -12000, "asset:stock aurora plate": 12000})
        cheap = event("own", "gain", 1, {"how": "contributed", "goods": [goods("plate", 10, 2000)]}, {"place": "aurora", "party": "pilot-6"})
        self.assertEqual(self.left(cheap, lent, self.gift("out", 4, 10)), {**cash, "equity:contributed pilot-6": -2000, "asset:stock aurora plate": 2000})
        self.assertEqual(self.left(cheap, lent, self.gift("out", 4, 16)), {
            **cash, "equity:contributed pilot-6": -2000, "asset:stock aurora plate": 2000 - 6 * 200, "equity:distributed pilot-5": 6 * 200})
        worn = event("l", "lose", 3, {"cause": "raid", "goods": [goods("plate", 12)]}, {"place": "aurora"})
        self.assertEqual(self.left(cheap, lent, worn, self.gift("out", 4, 8)), {
            **cash, "equity:contributed pilot-6": -2000, "equity:contributed pilot-5": -1600, "expense:loss:raid aurora plate": 12 * 500, "revenue:gain aurora plate pilot-5": 8 * 500 - 8 * 800})
        self.assertEqual(self.left(lent, self.plates("out", "sell", 4, 10, 9000)), {**cash, "asset:cash treasury": 109000, "equity:contributed pilot-5": -8000,
            "revenue:goods aurora plate pilot-5": -9000, "expense:goods aurora plate pilot-5": 8000})
        ship = event("in", "gain", 2, {"how": "contributed", "plant": [{"lot": "ship-9", "item": "hauler", "amount": "8000"}]}, {"place": "aurora", "party": "pilot-5"})
        away = lambda time: event("out", "close", time, {"into": [{"as": "distributed"}]}, {"lot": "ship-9", "party": "pilot-5"})
        self.assertEqual(self.left(ship, away(4)), cash)
        self.assertEqual(self.left(ship, away(3 + WEEK)), {**cash, "equity:contributed pilot-5": -8000, "equity:distributed pilot-5": 8000})

    def test_goods_that_are_set_aside_stay_in_the_pool_of_their_place(self):
        own = event("own", "gain", 1, {"how": "contributed", "goods": [goods("plate", 10, 5000)]}, {"place": "aurora", "party": "pilot-6"})
        more = event("b", "buy", 3, {"goods": [goods("plate", 10, 15000)], "by": [CASH]}, {"place": "aurora"})
        for word in ("reserve", "ask", "contract", "job"):
            keep = event("k", "begin", 2, {"as": word, "goods": [goods("plate", 10)], "from": {"place": "aurora"}}, {"lot": "kept-1", "place": "aurora"})
            sold = event("s", "sell", 4, {"goods": [goods("plate", 10, 8000)], "from": {"lot": "kept-1"}, "by": [CASH]}, {"place": "aurora", "party": "vega"})
            used = event("s", "use", 4, {"goods": [goods("plate", 10)], "from": {"lot": "kept-1"}}, {"lot": "kept-1", "place": "aurora"})
            with self.subTest(word=word):
                rest = {"equity:contributed pilot-6": -5000, "asset:stock aurora plate": 10000}
                self.assertEqual(self.left(own, keep, more), {**rest, "asset:cash treasury": 85000, "asset:stock aurora plate": 20000})
                if word == "job":
                    self.assertEqual(self.left(own, keep, more, used), {**rest, "asset:cash treasury": 85000, "asset:wip aurora kept-1": 10000})
                else:
                    self.assertEqual(self.left(own, keep, more, sold), {
                        **rest, "asset:cash treasury": 93000, "expense:goods aurora plate vega": 10000, "revenue:goods aurora plate vega": -8000})


class Holds(Case):
    HOLD = "hold:pilot-1"
    SPOTS = {"parties": [*Friends.TIES, {"id": "pilot-1", "kind": "member"}], "places": [{"id": name, "parent": above, "kind": kind} for name, above, kind in (
        ("north", None, "space"), ("aurora", "north", "station"), ("borealis", "north", "station"), ("treasury", None, "account"), ("hold:pilot-1", None, "ship"), ("hold:pilot-2", None, "ship"),
        ("locker-1", "aurora", "storage"), ("bag-1", "pilot-1", "storage"), ("bay-1", "hold:pilot-1", "storage"), ("yard-1", "north", "storage"))]}

    def left(self, *rows, **policy):
        entries = self.book([START, *rows], **{**self.SPOTS, **policy})
        return {key[3:]: amount for key, amount in balances(entries, {"cr"}).items() if key != "cr equity:opening"}

    def trade(self, name, kind, time, units, amount, place, shelf=None, party="vega"):
        hold = {"to" if kind == "buy" else "from": {"place": shelf}} if shelf else {}
        return event(name, kind, time, {"goods": [goods("plate", units, amount)], "by": [CASH], **hold}, {"party": party, "place": place})

    def carry(self, name, time, start, end, units=10, **at):
        return event(name, "move", time, {"goods": [goods("plate", units)], "from": {"place": start}, "to": {"place": end}}, at)

    def trip(self, lot, time, cost, source, target, start="aurora", end=None):
        return [event(f"{lot}-a", "begin", time, {"as": "run", "goods": [goods("plate", 10)], "from": {"place": source}}, {"lot": lot, "place": start}),
                event(f"{lot}-b", "spend", time, {"by": [{**CASH, "amount": str(cost)}], "into": [{"to": lot, "as": "fuel"}]}),
                event(f"{lot}-c", "yield", time + 1, {"how": "landed", "goods": [goods("plate", 10)], "final": True, "to": {"place": target}}, {"lot": lot, **({"place": end} if end else {})})]

    def own(self, shelf=None, place="aurora"):
        return self.trade("own", "buy", 1, 10, 10000, place, shelf, "kestrel")

    def never(self, shelf, place):
        return {"asset:cash treasury": 100000 - 10000 + 20000 - 21000, f"asset:stock {shelf} plate": 10000, f"expense:other {place} plate vega": 21000 - 20000}

    def twice(self, shelf, place="aurora"):
        return {"asset:cash treasury": 89000, f"asset:stock {shelf} plate": 21000, f"revenue:goods {place} plate vega": -20000, f"expense:goods {place} plate vega": 10000}

    def test_a_hold_is_no_place_to_come_back_to(self):
        rows = [self.own(), self.trade("more", "buy", 1, 10, 10000, "borealis", party="kestrel"), self.carry("a", 2, "aurora", self.HOLD), self.carry("b", 3, self.HOLD, "yard-1"),
                *self.trip("haul-1", 4, 800, "borealis", "yard-1", "borealis"), self.carry("c", 6, "yard-1", self.HOLD)]
        paid = {"asset:cash treasury": 100000 - 20000 - 800}
        self.assertEqual(self.left(*rows), {**paid, "asset:stock yard-1 plate": 10400, f"asset:stock {self.HOLD} plate": 20800 * 10 // 20})
        self.assertEqual(self.left(*rows, self.carry("d", 7, self.HOLD, "aurora")), {**paid, "asset:stock yard-1 plate": 10400, "asset:stock aurora plate": 10000, "expense:freight aurora plate": 400})
        self.assertEqual(self.left(*rows, places=[])[f"expense:freight {self.HOLD} plate"], 400)

    def test_a_docked_ship_is_at_the_station(self):
        sold = lambda place="aurora", shelf=None: self.trade("s", "sell", 3, 10, 20000, place, shelf)
        back = lambda place="aurora", shelf=None: self.trade("t", "buy", 5, 10, 21000, place, shelf)
        loaded = lambda shelf=self.HOLD: self.carry("c", 2, "aurora", shelf)
        for shelf in (self.HOLD, "locker-1", "bag-1", "bay-1"):
            with self.subTest(shelf=shelf):
                self.assertEqual(self.left(self.own(), sold(), back(shelf=shelf)), self.never(shelf, "aurora"))
                self.assertEqual(self.left(self.own(), loaded(shelf), sold(shelf=shelf), back()), self.never("aurora", "aurora"))
                self.assertEqual(self.left(self.own(), loaded(shelf), sold(shelf=shelf), back("borealis")), self.twice("borealis"))
        self.assertEqual(self.left(self.own(), sold(), back("borealis", self.HOLD)), self.twice(self.HOLD))
        self.assertEqual(self.left(self.own(), loaded("yard-1"), sold(shelf="yard-1"), back()), self.twice("aurora"))
        self.assertEqual(self.left(self.own(), loaded("locker-1"), sold("locker-1"), back()), self.never("aurora", "aurora"))
        self.assertEqual(self.left(self.own(), loaded("locker-1"), sold("locker-1"), back("borealis")), self.twice("borealis", "locker-1"))

    def test_a_station_that_nobody_wrote_down_is_no_other_one(self):
        sold = lambda name, time, amount, place, units=5: self.trade(name, "sell", time, units, amount, place, self.HOLD)
        loaded, back = self.carry("c", 2, "aurora", self.HOLD), lambda place, units=5, amount=5000: self.trade("t", "buy", 6, units, amount, place)
        self.assertEqual(self.left(self.own(), self.trade("s", "sell", 3, 10, 20000, "aurora"), back(self.HOLD, 10, 21000)), self.never(self.HOLD, self.HOLD))
        self.assertEqual(self.left(self.own(), loaded, sold("s", 3, 20000, self.HOLD, 10), back("borealis", 10, 21000)), self.never("borealis", "borealis"))
        deals = [self.own(), loaded, sold("s", 3, 10000, "borealis"), sold("r", 4, 6000, self.HOLD)]
        stays = lambda shelf, place, amount, gain: {"asset:cash treasury": 101000, f"asset:stock {shelf} plate": 5000, f"revenue:goods {place} plate vega": -amount, f"expense:goods {place} plate vega": 5000, f"revenue:gain {shelf} plate vega": -gain}
        self.assertEqual(self.left(*deals, back("aurora")), stays("aurora", "borealis", 10000, 6000 - 5000))
        self.assertEqual(self.left(*deals, back("borealis")), stays("borealis", self.HOLD, 6000, 10000 - 5000))
        self.assertEqual(self.left(*deals, back(self.HOLD)), stays(self.HOLD, self.HOLD, 6000, 10000 - 5000))

    def test_each_half_of_a_hold_takes_its_own_freight_along(self):
        rows, home = [self.own(self.HOLD), *self.trip("out-1", 2, 800, self.HOLD, self.HOLD, "aurora", "borealis")], self.carry("x", 5, self.HOLD, "aurora", 5)
        used = event("u", "use", 4, {"goods": [goods("plate", 5)], "from": {"place": self.HOLD}, "into": [{"as": "supplies"}]}, {"place": "aurora"})
        ways = {"sold": (self.trade("s", "sell", 4, 5, 20000, "aurora", self.HOLD), 20000, 0, {
                    "revenue:goods aurora plate vega": -20000, "expense:goods aurora plate vega": 5000, "expense:freight aurora plate vega": 400, "expense:freight aurora plate": 400}),
                "used": (used, 0, 0, {"expense:supplies aurora plate": 5000, "expense:freight aurora plate": 800}),
                "brought home": (self.carry("h", 4, self.HOLD, "aurora", 5), 0, 5000, {"expense:freight aurora plate": 800})}
        for way, (half, cash, stock, result) in ways.items():
            with self.subTest(way=way):
                self.assertEqual(self.left(*rows, half, home), {"asset:cash treasury": 100000 - 10000 - 800 + cash, "asset:stock aurora plate": 5000 + stock, **result})

    def test_what_comes_into_a_hold_leaves_the_station_with_the_ship(self):
        out, home = self.trip("out-1", 6, 800, self.HOLD, self.HOLD, "aurora", "borealis"), lambda shelf, end="aurora": self.trip("home-1", 8, 500, self.HOLD, shelf, "borealis", end)
        self.assertEqual(self.left(self.own(self.HOLD), *out), {"asset:cash treasury": 89200, f"asset:stock {self.HOLD} plate": 10800})
        for shelf, end in ((self.HOLD, "aurora"), ("aurora", "aurora"), ("aurora", None), ("locker-1", None), ("bag-1", "aurora")):
            with self.subTest(shelf=shelf):
                self.assertEqual(self.left(self.own(self.HOLD), *out, *home(shelf, end)), {"asset:cash treasury": 88700, f"asset:stock {shelf} plate": 10000, f"expense:freight {shelf} plate home-1": 1300})
        self.assertEqual(self.left(self.own(self.HOLD), *out, *home(self.HOLD, None)), {"asset:cash treasury": 88700, f"asset:stock {self.HOLD} plate": 11300})
        self.assertEqual(self.left(self.own(self.HOLD), *out, *home("borealis", "borealis")), {"asset:cash treasury": 88700, "asset:stock borealis plate": 10800, "expense:freight borealis plate home-1": 500})
        aboard, at = {"to": {"place": self.HOLD}}, {"place": "aurora"}
        dug = [event("dig-a", "begin", 1, {"as": "run"}, {"lot": "dig-1", **at}), event("dig-b", "spend", 1, {"by": [{**CASH, "amount": "10000"}], "into": [{"to": "dig-1"}]}),
               event("dig-c", "yield", 2, {"goods": [goods("plate", 10)], "final": True, **aboard}, {"lot": "dig-1", **at})]
        lost = [self.own(place="borealis"), event("l", "lose", 2, {"cause": "raid", "goods": [goods("plate", 10)]}, {"place": "borealis"}), event("r", "gain", 3, {"how": "recovered", "goods": [goods("plate", 10, of="l")], **aboard}, at)]
        brought = [self.trade("own", "buy", 1, 10, 9000, "yard-1", party="kestrel"), *self.trip("in-1", 2, 1000, "yard-1", self.HOLD, "yard-1", "aurora")]
        ways = {"bought": [self.own(self.HOLD)], "landed": brought, "mined": dug, "recovered": lost,
                "bought back": [self.own(), self.trade("s", "sell", 2, 10, 500, "aurora"), self.trade("t", "buy", 3, 10, 500, "aurora", self.HOLD)],
                "contributed": [event("g", "gain", 1, {"how": "contributed", "goods": [goods("plate", 10, 10000)], **aboard}, {**at, "party": "pilot-5"})],
                "opened": [event("o", "open", 0, {"goods": [goods("plate", 10, 10000, place=self.HOLD)]}, at)]}
        for (way, rows), (leaves, trip, freight) in product(ways.items(), (("by an entry", out, 800 + 500), ("unseen", [], 500))):
            with self.subTest(way=way, the_ship_leaves=leaves):
                left = self.left(*rows, *trip, *home("aurora"))
                self.assertEqual((left["asset:stock aurora plate"], left["expense:freight aurora plate home-1"]), (10000, freight))

    def test_what_goes_from_hold_to_hold_stays_at_the_station(self):
        out = self.trip("out-1", 2, 800, self.HOLD, self.HOLD, "aurora", "borealis")
        over, home = self.carry("x", 4, self.HOLD, "hold:pilot-2", place="borealis"), self.carry("y", 5, "hold:pilot-2", "aurora")
        self.assertEqual(self.left(self.own(self.HOLD), *out, over), {"asset:cash treasury": 89200, "asset:stock hold:pilot-2 plate": 10800})
        self.assertEqual(self.left(self.own(self.HOLD), *out, over, home), {"asset:cash treasury": 89200, "asset:stock aurora plate": 10000, "expense:freight aurora plate": 800})
        there = self.carry("x", 4, self.HOLD, "hold:pilot-2", place="aurora")
        self.assertEqual(self.left(self.own(self.HOLD), *out, there), {"asset:cash treasury": 89200, "asset:stock hold:pilot-2 plate": 10000, "expense:freight hold:pilot-2 plate": 800})

    def test_what_comes_out_of_a_hold_has_come_back_to_the_station(self):
        out, taken = self.trip("out-1", 2, 800, self.HOLD, self.HOLD, "aurora", "borealis"), {"goods": [goods("plate", 10)], "from": {"place": self.HOLD}}
        rows, cash = [self.own(self.HOLD), *out], {"asset:cash treasury": 89200}
        sold = lambda place, party="vega": self.left(*rows, self.trade("s", "sell", 4, 10, 20000, place, self.HOLD, party))
        gone = lambda place, cost, **more: {"asset:cash treasury": 109200, f"revenue:goods {place} plate vega": -20000, f"expense:goods {place} plate vega": cost, **more}
        self.assertEqual(sold("aurora"), gone("aurora", 10000, **{"expense:freight aurora plate vega": 800}))
        self.assertEqual([sold("borealis"), sold("yard-1"), sold(self.HOLD)], [gone("borealis", 10800), gone("yard-1", 10800), gone(self.HOLD, 10800)])
        self.assertEqual(sold("aurora", "kestrel"), {"asset:cash treasury": 109200, "revenue:gain aurora plate kestrel": 10000 - 20000, "expense:freight aurora plate kestrel": 800})
        ways = {"used": (event("u", "use", 4, {**taken, "into": [{"as": "supplies"}]}, {"place": "aurora"}), {"expense:supplies aurora plate": 10000}),
                "lost": (event("l", "lose", 4, {**taken, "cause": "raid"}, {"place": "aurora"}), {"expense:loss:raid aurora plate": 10000}),
                "swapped": (event("w", "buy", 4, {"goods": [goods("crate", 5)], "give": [goods("plate", 10, place=self.HOLD)]}, {"party": "vega", "place": "aurora"}), {"asset:stock aurora crate": 10000}),
                "built in": (event("j", "begin", 4, {"as": "job"}, {"lot": "job-1", "place": "aurora"}), {"asset:wip aurora job-1": 10000})}
        for way, (row, left) in ways.items():
            with self.subTest(way=way):
                more = [event("k", "use", 5, {**taken, "into": [{"to": "job-1"}]}, {"place": "aurora"})] if way == "built in" else []
                found = self.left(*rows, row, *more)
                freight = {key: found.pop(key) for key in list(found) if key.startswith("expense:freight")}
                self.assertEqual((found, sum(freight.values())), ({**cash, **left}, 800))

    def test_what_the_trips_added_comes_back_with_the_goods(self):
        rows, there, plates = [self.own(self.HOLD), *self.trip("out-1", 2, 800, self.HOLD, self.HOLD, "aurora", "borealis")], {"place": "borealis"}, lambda units, **more: {"goods": [goods("plate", units, **more)]}
        out, into, friend, at_home = {"from": {"place": self.HOLD}}, {"to": {"place": self.HOLD}}, {**there, "party": "pilot-5"}, {"place": "aurora"}
        sale = lambda units, amount: [self.trade("s", "sell", 4, units, amount, "borealis", self.HOLD), self.trade("t", "buy", 5, units, amount, "borealis", self.HOLD)]
        gone = event("n", "count", 4, plates(0), {"place": self.HOLD})
        found = lambda units: event("f", "move", 4, {**plates(units, of="n", place=self.HOLD), "to": at_home})
        job = [event("j", "begin", 4, {"as": "job", **plates(10), **out, "makes": [goods("gear", 1)]}, {"lot": "job-1", **there}), *(event(name, "count", time, {"goods": [goods("gear", units, lot="job-1")]}) for name, time, units in (("n", 5, 0), ("m", 6, 1))),
               event("k", "close", 7, {**into, "into": [{"as": "waste"}]}, {"lot": "job-1"})]
        ways = {"never left": [], "sold": sale(10, 20000), "sold in part": sale(4, 7000),
                "given to a friend": [event("g", "use", 4, {**plates(10), **out, "into": [{"as": "distributed"}]}, friend), event("r", "gain", 5, {"how": "contributed", **plates(10, amount=None), **into}, friend)],
                "given in part": [event("g", "use", 4, {**plates(9), **out, "into": [{"as": "distributed", "weight": "2"}, {"as": "aid", "weight": "1", "party": "vega"}]}, friend),
                                  event("r", "gain", 5, {"how": "contributed", **plates(6, amount=None), **into}, friend), event("q", "gain", 5, {"how": "given", **plates(3, amount=None), **into}, {**there, "party": "vega"})],
                "lost": [event("l", "lose", 4, {**plates(10), **out, "cause": "raid"}, there), event("r", "gain", 5, {"how": "recovered", **plates(10, of="l"), **into}, there)],
                "missing": [gone, found(10)], "waiting in a missing job": job}
        for way, more in ways.items():
            with self.subTest(way=way):
                left = self.left(*rows, *more, *([] if way == "missing" else [self.carry("h", 9, self.HOLD, "aurora")]))
                self.assertEqual({key: amount for key, amount in left.items() if "stock" in key or "freight" in key}, {"asset:stock aurora plate": 10000, "expense:freight aurora plate": 800})
        used = event("u", "use", 4, {**plates(4, of="n", place=self.HOLD), "into": [{"as": "supplies"}]}, there)
        self.assertEqual(self.left(*rows, gone, used, found(6)), {"asset:cash treasury": 89200, "expense:supplies borealis plate": 4320, "asset:stock aurora plate": 6000, "expense:freight aurora plate": 480})

    def test_a_part_that_comes_back_brings_its_part_of_what_the_trips_added(self):
        rows = [self.own(self.HOLD), *self.trip("out-1", 2, 800, self.HOLD, self.HOLD, "aurora", "borealis"), self.trade("s", "sell", 4, 10, 20000, "borealis", self.HOLD)]
        back = lambda name, time, units, amount, party="vega": self.trade(name, "buy", time, units, amount, "borealis", self.HOLD, party)
        shown = lambda units, *more: {key: amount for key, amount in self.left(*rows, *more, self.carry("h", 9, self.HOLD, "aurora", units)).items() if "stock" in key or "freight" in key}
        half = [back("t", 5, 5, 10000), back("k", 6, 5, 9000, "kestrel")]
        self.assertEqual(shown(10, *half), {"asset:stock aurora plate": 5000 + 9000, "expense:freight aurora plate": 400})
        both = [back("t", 5, 5, 10000), back("u", 6, 5, 10000), back("k", 7, 10, 30000, "kestrel")]
        self.assertEqual(shown(20, *both), {"asset:stock aurora plate": 10000 + 800 + 30000 - 400, "expense:freight aurora plate": 400})

    def test_what_is_sold_at_the_station_never_left_it(self):
        haul = [self.trade("more", "buy", 3, 10, 12000, "borealis", party="kestrel"), *self.trip("haul-1", 4, 800, "borealis", "aurora", "borealis")]
        left = lambda place, *rows: self.left(*rows, self.trade("s", "sell", 2, 10, 20000, place, self.HOLD), *haul)
        for rows in ([self.own(self.HOLD)], [self.own(), self.carry("c", 1, "aurora", self.HOLD)]):
            stays = left("aurora", *rows)
            self.assertEqual((stays["asset:stock aurora plate"], [key for key in stays if "freight" in key]), (12800, []))
            leaves = left("borealis", *rows)
            self.assertEqual((leaves["asset:stock aurora plate"], leaves["expense:freight aurora plate haul-1"]), (12000, 800))

    def test_a_sale_out_of_a_hold_shows_what_the_station_takes(self):
        gas = [event("gas", "gain", 1, {"how": "mined", "goods": [goods("gas", 1, None)], "to": {"place": self.HOLD}}, {"place": "aurora"}), event("last", "sell", 2, {
            "goods": [goods("gas", 1, 10000, place=self.HOLD)], "by": [CASH], "charges": [{"as": "fee", "amount": "500"}]}, {"place": "aurora"})]
        gift = event("g", "use", 3, {"goods": [goods("plate", 10)], "into": [{"as": "distributed"}]}, {"place": "aurora", "party": "pilot-5"})
        left = self.left(self.own(), *gas, gift, quotes=[quote("plate", 100, 10)])
        self.assertEqual((left["equity:distributed pilot-5"], left["expense:impairment:price aurora plate pilot-5"]), (1000 - 50, 10000 - 950))

    def test_a_moment_waits_for_what_comes_in_at_a_station_nobody_named(self):
        for sale, purchase in ("ab", "ba"):
            sold, back = self.trade(sale, "sell", 3, 10, 20000, "aurora"), lambda place, shelf=None: self.trade(purchase, "buy", 3, 10, 21000, place, shelf)
            with self.subTest(sale=sale):
                self.assertEqual(self.left(self.own(), sold, back(self.HOLD)), {"asset:cash treasury": 89000, f"asset:stock {self.HOLD} plate": 21000, "revenue:gain aurora plate vega": 10000 - 20000})
                self.assertEqual(self.left(self.own(), sold, back("aurora")), self.never("aurora", "aurora"))
                self.assertEqual(self.left(self.own(), sold, back("borealis", self.HOLD)), self.twice(self.HOLD))
                away = self.trade(sale, "sell", 3, 10, 20000, self.HOLD)
                self.assertEqual(self.left(self.own(self.HOLD), away, back("borealis")), {"asset:cash treasury": 89000, "asset:stock borealis plate": 21000, f"revenue:gain {self.HOLD} plate vega": 10000 - 20000})


class Prices(Case):
    AURORA = {"to": {"place": "aurora"}, "final": True}

    def trip(self, cost, data, *quotes, time=4, goods_aboard=(), **policy):
        aboard = {"goods": list(goods_aboard), "from": {"place": "quarry"}} if goods_aboard else {}
        rows = [START, event("r", "begin", 2, {"as": "run", **aboard}, {"lot": "trip-1", "place": "quarry"}),
                event("s", "spend", 3, {"by": [{**CASH, "amount": str(cost)}], "into": [{"to": "trip-1", "as": "fuel"}]}),
                event("y", "yield", time, data, {"lot": "trip-1"})]
        return self.piles(rows, quotes, **policy)

    def lands(self, cost, brings, *quotes, **rest):
        return self.trip(cost, {"goods": brings, **self.AURORA}, *quotes, **rest)

    def piles(self, rows, quotes, **policy):
        found, out = balances(self.book(rows, quotes=list(quotes), **policy)), defaultdict(lambda: [0, 0])
        for key, amount in found.items():
            unit, account, *dims = key.split(" ")
            if account in ("asset:stock", "asset:plant") and dims[0] != "quarry":
                out[" ".join(dims).replace("aurora ", "")][0] += amount
            elif account in ("asset:wip:fuel", "expense:fuel"):
                out[account.split(":")[0]][0] += amount
            elif unit.startswith("unpriced:") and account in ("held:free", "held:service") and dims[0] != "quarry":
                out[" ".join([*dims[:1], unit[9:], *dims[1:]]).replace("aurora ", "")][1] += amount
        return {key: tuple(value) for key, value in out.items()}

    def test_the_rows_of_the_standard(self):
        self.assertEqual(self.lands(5000, [goods("ore", 24), goods("gas", 16)]), {"ore": (3000, 0), "gas": (2000, 0)})
        self.assertEqual(self.lands(5000, [goods("crystal", 10), goods("gravel", 40)], quote("crystal", 1000, 10)), {"crystal": (5000, 0), "gravel": (0, 40)})
        self.assertEqual(self.lands(5000, [goods("pearl", 10), goods("gravel", 44)], quote("pearl", 1000, 4)), {"pearl": (4120, 0), "gravel": (880, 0)})
        self.assertEqual(self.lands(4800, [goods("scrap", 2), goods("plate", 10)], quote("scrap", 200)), {"scrap": (400, 0), "plate": (4400, 0)})
        entries = self.book([START, event("e", "earn", 1, {"services": [{"as": "meal", "amount": "2000"}, {"as": "trip", "amount": "8000"}, {"as": "advice"}],
                                                          "by": [{**CASH, "amount": "15000"}]}, {"party": "guests"})])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 115000, "cr revenue:service:meal guests": -2000,
                              "cr revenue:service:trip guests": -8000, "cr revenue:service:advice guests": -5000})

    def test_credits_of_the_same_trip_take_part_with_their_amount(self):
        ore = lambda credits: {"goods": [goods("ore", 5)], "into": [{"as": "kind", "weight": str(credits)}], **self.AURORA}
        self.assertEqual(self.trip(4600, ore(20000), quote("ore", 600)), {"ore": (600, 0), "expense": (4000, 0)})
        self.assertEqual(self.trip(4600, ore(20000)), {"ore": (0, 5), "expense": (4600, 0)})
        self.assertEqual(self.trip(4600, ore(2000)), {"ore": (2600, 0), "expense": (2000, 0)})

    def test_a_price_reaches_as_far_as_its_depth(self):
        both, four = [goods("crystal", 10), goods("gravel", 40)], quote("crystal", 1000, 4)
        self.assertEqual(self.lands(5000, both, four), {"crystal": (4000 + 130, 0), "gravel": (870, 0)})
        self.assertEqual(self.lands(3000, both, four), {"crystal": (3000, 6), "gravel": (0, 40)})
        self.assertEqual(self.lands(4000, both, four), {"crystal": (4000, 6), "gravel": (0, 40)})
        prices = [quote("crystal", 1000, 100), quote("crystal", 1200, 3, place="borealis"), quote("ore", 500, 90)]
        self.assertEqual(self.lands(7800, [goods("crystal", 10), goods("ore", 10)], *prices), {"crystal": (5300, 0), "ore": (2500, 0)})
        for nothing in (quote("crystal", 1000, None), quote("crystal", 1000, 0), quote("crystal", 0, 9), quote("crystal", 1000, side="ask")):
            self.assertEqual(self.lands(5000, both, nothing), {"crystal": (1000, 0), "gravel": (4000, 0)})

    def test_a_kind_on_two_lines_shares_its_price(self):
        brings = [goods("crystal", 6), goods("crystal", 4, place="borealis"), goods("gravel", 10)]
        self.assertEqual(self.lands(6000, brings, quote("crystal", 1000, 5)), {"crystal": (3000 + 200, 0), "borealis crystal": (2000 + 133, 0), "gravel": (667, 0)})
        self.assertEqual(self.lands(3000, brings, quote("crystal", 1000, 5)), {"crystal": (1800, 3), "borealis crystal": (1200, 2), "gravel": (0, 10)})

    def test_one_kind_needs_no_price(self):
        few = quote("crystal", 1000, 4)
        self.assertEqual(self.lands(3000, [goods("crystal", 10)], few), {"crystal": (3000, 0)})
        self.assertEqual(self.lands(3000, [goods("crystal", 6), goods("crystal", 4, place="borealis")], few), {"crystal": (1800, 0), "borealis crystal": (1200, 0)})

    def test_a_price_is_good_for_a_day(self):
        both, day = [goods("crystal", 10), goods("gravel", 40)], 86400000
        priced, bare = {"crystal": (5000, 0), "gravel": (0, 40)}, {"crystal": (1000, 0), "gravel": (4000, 0)}
        crystals = lambda at, depth=10, **rest: quote("crystal", 1000, depth, at, **rest)
        self.assertEqual(self.lands(5000, both, crystals(10), time=10), priced)
        self.assertEqual(self.lands(5000, both, crystals(10), time=10 + day), priced)
        self.assertEqual(self.lands(5000, both, crystals(10), time=11 + day), bare)
        self.assertEqual(self.lands(5000, both, crystals(11), time=10), bare)
        self.assertEqual(self.lands(5000, both, crystals(5), crystals(9, None), time=10), bare)
        self.assertEqual(self.lands(5000, both, crystals(9, 10), crystals(5, None), crystals(12, None), time=10), priced)
        self.assertEqual(self.lands(5000, both, crystals(5), crystals(9, None, place="borealis"), time=10), priced)

    def test_a_bid_that_hopes_for_a_bargain_is_no_price(self):
        both, day = [goods("crystal", 10), goods("gravel", 40)], 86400000
        priced, bare = {"crystal": (5000, 0), "gravel": (0, 40)}, {"crystal": (1000, 0), "gravel": (4000, 0)}
        asks = lambda price, depth=10, at=1, place="aurora": quote("crystal", price, depth, at, side="ask", place=place)
        lands = lambda *offers, at=1, time=4: self.lands(5000, both, quote("crystal", 1000, 10, at), *offers, time=time)
        self.assertEqual([lands(asks(price)) for price in (2000, 2001)], [priced, bare])
        self.assertEqual(lands(asks(2001, None), asks(0)), priced)
        self.assertEqual(lands(asks(2001, 4)), bare)
        self.assertEqual(lands(asks(2001), asks(100, place="borealis")), bare)
        self.assertEqual(lands(asks(3000, 4), asks(1333, 6, place="borealis")), priced)
        self.assertEqual(lands(asks(3000, 4), asks(1334, 6, place="borealis")), bare)
        self.assertEqual(lands(asks(9000, at=2)), priced)
        self.assertEqual(lands(asks(9000), asks(1500, at=2), at=3), priced)
        self.assertEqual([lands(asks(9000), at=1 + later + day, time=1 + later + day) for later in (0, 1)], [bare, priced])

    def test_a_policy_says_how_long_a_price_is_good(self):
        both, crystals, day = [goods("crystal", 10), goods("gravel", 40)], quote("crystal", 1000, 10, 4), 86400000
        priced, bare = {"crystal": (5000, 0), "gravel": (0, 40)}, {"crystal": (1000, 0), "gravel": (4000, 0)}
        limits = {"freshMs": str(2 * day), "reason": "The way to Borealis is long"}
        if "limits" in self.run_book([START], limits=limits).stderr:
            self.skipTest("this policy has no limits yet")
        self.assertEqual([self.lands(5000, both, crystals, time=4 + 2 * day + later, limits=limits) for later in (0, 1)], [priced, bare])
        self.assertEqual([self.lands(5000, both, crystals, time=4 + day + later) for later in (0, 1)], [priced, bare])

    def test_what_is_bought_is_shared_by_asks_and_what_is_sold_by_bids(self):
        prices = [quote("water", 1000, side="ask"), quote("tea", 2000, side="ask"), quote("water", 1000), quote("tea", 2500)]
        pair = [goods("water", 4), goods("tea", 2)]
        bought = lambda total, lines, *quotes, **rest: self.piles([START, event("b", "buy", 2, {"goods": lines, "total": str(total), "by": [CASH], **rest}, {"place": "aurora"})], quotes)
        self.assertEqual(bought(9600, pair, *prices), {"water": (4800, 0), "tea": (4800, 0)})
        self.assertEqual(bought(9600, pair), {"water": (6400, 0), "tea": (3200, 0)})
        badge = [*pair, goods("badge", 1)]
        self.assertEqual(bought(9600, badge, *prices), {"water": (4000, 0), "tea": (4000, 0), "badge": (1600, 0)})
        self.assertEqual(bought(6000, badge, *prices, charges=[{"as": "fee", "amount": "80"}]), {"water": (3040, 0), "tea": (3040, 0), "badge": (0, 1)})
        swap = [START, event("o", "buy", 1, {"goods": [goods("ore", 10, 6000)], "by": [CASH]}, {"place": "aurora"}), event("b", "buy", 2, {"goods": badge, "give": [goods("ore", 10)]}, {"place": "aurora"})]
        self.assertEqual(self.piles(swap, prices), {"water": (3000, 0), "tea": (3000, 0), "badge": (0, 1)})
        ship = {"plant": [{"lot": "ship-1", "item": "hauler"}]}
        self.assertEqual(bought(9600, pair[:1], *prices, quote("hauler", 8000, 1, side="ask"), **ship), {"water": (3200, 0), "hauler ship-1": (6400, 0)})
        ship["plant"][0]["weight"] = "0"
        self.assertEqual(bought(3000, pair[:1], *prices, **ship), {"water": (3000, 0), "hauler ship-1": (0, 1)})
        places = [quote("water", 1500, 9, side="ask", place="borealis"), quote("water", 1000, 2, side="ask"), quote("tea", 2000, side="ask")]
        self.assertEqual(bought(9000, pair, *places), {"water": (2 * 1000 + 2 * 1500, 0), "tea": (4000, 0)})
        rows = [START, event("b", "buy", 1, {"goods": [goods("water", 4, 40), goods("tea", 2, 60)], "by": [CASH]}, {"place": "aurora"}),
                event("s", "sell", 2, {"goods": pair, "by": [{**CASH, "amount": "9000"}]}, {"place": "aurora"})]
        sold = lambda *quotes: [amount for key, amount in sorted(balances(self.book(rows, quotes=list(quotes))).items()) if " revenue:goods " in key]
        self.assertEqual([sold(*prices), sold(*prices[:2]), sold(prices[2])], [[-5000, -4000], [-3000, -6000], [-5000, -4000]])

    def test_what_is_still_to_come_waits_for_its_part(self):
        parts = {"goods": [goods("plate", 8), goods("scrap", 2)], "to": {"place": "aurora"}, "left": "10"}
        self.assertEqual(self.trip(9600, parts, quote("plate", 750), quote("scrap", 200)), {"plate": (4500, 0), "scrap": (300, 0), "asset": (4800, 0)})
        self.assertEqual(self.trip(9600, parts), {"plate": (3840, 0), "scrap": (960, 0), "asset": (4800, 0)})
        ship = lambda name, **weight: {"lot": name, "item": "hauler", "place": "aurora", **weight}
        self.assertEqual(self.trip(9600, {"how": "looted", "plant": [ship("ship-1", weight="6000"), ship("ship-2", weight="3000")], "left": "3000"}),
                         {"hauler ship-1": (4800, 0), "hauler ship-2": (2400, 0), "asset": (2400, 0)})
        self.assertEqual(self.trip(9600, {"how": "looted", "plant": [ship("ship-1")], "left": "2"}), {"hauler ship-1": (3200, 0), "asset": (6400, 0)})

    def test_a_ship_takes_part_with_its_price_or_what_its_parts_cost(self):
        prize = lambda **line: {"goods": [goods("scrap", 4)], "plant": [{"lot": "ship-9", "item": "hauler", **line}], "how": "looted", **self.AURORA}
        scrap, hauler = quote("scrap", 500), quote("hauler", 8000, 1)
        shared = {"scrap": (1000, 0), "hauler ship-9": (4000, 0)}
        self.assertEqual(self.trip(5000, prize(place="aurora"), scrap, hauler), shared)
        self.assertEqual(self.trip(5000, prize(place="aurora", weight="8000"), scrap), shared)
        self.assertEqual(self.trip(5000, prize(place="aurora", weight="0"), scrap), {"scrap": (5000, 0), "hauler ship-9": (0, 1)})
        self.assertEqual(self.trip(9000, prize(place="aurora"), hauler), {"scrap": (1000, 0), "hauler ship-9": (8000, 0)})

    def test_own_goods_on_board_take_part_with_what_they_cost(self):
        own = event("own", "gain", 1, {"how": "contributed", "goods": [goods("plate", 10, 4800), goods("crate", 20, 4000), goods("shell", 6, None)]}, {"place": "quarry"})
        def landed(*quotes, load=(("plate", 10), ("crate", 20))):
            rows = [START, own, event("r", "begin", 2, {"as": "run", "goods": [goods(*one) for one in load], "from": {"place": "quarry"}}, {"lot": "trip-1", "place": "quarry"}),
                    event("s", "spend", 3, {"by": [{**CASH, "amount": "1200"}], "into": [{"to": "trip-1", "as": "fuel"}]}),
                    event("y", "yield", 4, {"how": "landed", "goods": [goods(*one) for one in load], **self.AURORA}, {"lot": "trip-1"})]
            return self.piles(rows, quotes)
        self.assertEqual(landed(quote("plate", 800)), {"plate": (4800 + 800, 0), "crate": (4000 + 400, 0)})
        self.assertEqual(landed(quote("plate", 800, 5)), {"plate": (4800 + 738, 0), "crate": (4000 + 462, 0)})
        self.assertEqual(landed(), {"plate": (4800 + 400, 0), "crate": (4000 + 800, 0)})
        self.assertEqual(landed(quote("plate", 800), load=(("plate", 10), ("shell", 6))), {"plate": (4800 + 1200, 0), "shell": (0, 6)})

    def test_unpriced_inputs_add_to_what_took_nothing(self):
        rows = [START, event("a", "buy", 1, {"goods": [goods("ore", 20, 4000)], "by": [CASH]}, {"place": "foundry"}),
                event("b", "gain", 1, {"how": "mined", "goods": [goods("ore", 10, None)]}, {"place": "foundry"}),
                event("o", "begin", 2, {"as": "job", "goods": [goods("ore", 30)], "from": {"place": "foundry"}}, {"lot": "job-1", "place": "foundry"}),
                event("y", "yield", 3, {"used": [goods("ore", 30)], "goods": [goods("crystal", 10), goods("gravel", 5)], **self.AURORA}, {"lot": "job-1"})]
        self.assertEqual(self.piles(rows, [quote("crystal", 10000, 4)]), {"crystal": (4000, 6 + 2), "gravel": (0, 5)})
        self.assertEqual(self.piles(rows, [quote("crystal", 500, 4)]), {"crystal": (2000 + 1091, 4), "gravel": (909, 2)})

    def test_an_event_without_a_time_knows_no_price(self):
        lines = {"goods": [goods("water", 4), goods("tea", 2)], "total": "9600", "by": [CASH]}
        blind = {**event("b", "buy", None, lines, {"place": "aurora"}), "observedMs": "9", "admittedMs": "9"}
        entries = self.book([START, blind], quotes=[quote("water", 1000, side="ask"), quote("tea", 2000, side="ask")])
        self.assertEqual([move["amount"] for move in entries[1]["moves"]], ["6400", "3200", "4", "2"])


class Unknown(Case):
    def test_unpriced_units_travel_with_the_pool(self):
        entries = self.book([
            START, event("a", "buy", 1, {"goods": [goods("ore", 6, 600)], "by": [CASH]}, {"place": "quarry"}),
            event("b", "gain", 2, {"how": "mined", "goods": [goods("ore", 4, None)]}, {"place": "quarry"}),
            event("m", "move", 3, {"goods": [goods("ore", 5)], "from": {"place": "quarry"}, "to": {"place": "aurora"}}),
            event("s", "sell", 4, {"goods": [goods("ore", 3, 900)], "by": [CASH]}, {"place": "aurora"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 100300, "cr asset:stock quarry ore": 300, "cr asset:stock aurora ore": 120,
            "cr expense:goods aurora ore": 180, "cr revenue:goods aurora ore": -900})
        self.expect(entries, {"unpriced:ore in:mined quarry": -4, "unpriced:ore held:free quarry": 2, "unpriced:ore held:free aurora": 1,
                              "unpriced:ore out:sold aurora": 1})

    def test_output_is_as_unpriced_as_its_worst_input(self):
        entries = self.book([
            START, event("a", "buy", 1, {"goods": [goods("ore", 6, 600), goods("coal", 5, 50)], "by": [CASH]}, {"place": "foundry"}),
            event("b", "gain", 2, {"how": "mined", "goods": [goods("ore", 4, None)]}, {"place": "foundry"}),
            event("o", "begin", 3, {"as": "job", "goods": [goods("ore", 10), goods("coal", 5)], "from": {"place": "foundry"}}, {"lot": "job-1", "place": "foundry"}),
            event("y", "yield", 4, {"used": [goods("ore", 10), goods("coal", 5)], "goods": [goods("plate", 3), goods("slag", 2)], "final": True}, {"lot": "job-1"})],
            quotes=[quote("plate", 1000)])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99350, "cr asset:stock foundry plate": 650})
        self.expect(entries, {"unpriced:plate held:free foundry": 2, "unpriced:plate in:made foundry job-1": -2,
                              "unpriced:slag held:free foundry": 2, "unpriced:slag in:made foundry job-1": -2}, "unpriced:plate", "unpriced:slag")

    def test_the_least_known_input_decides(self):
        entries = self.book([
            START, event("a", "buy", 1, {"goods": [goods("ore", 5, 500), goods("coal", 9, 90)], "by": [CASH]}, {"place": "foundry"}),
            event("b", "gain", 1, {"how": "mined", "goods": [goods("ore", 5, None), goods("coal", 1, None)]}, {"place": "foundry"}),
            event("o", "begin", 2, {"as": "job", "goods": [goods("ore", 10), goods("coal", 10)], "from": {"place": "foundry"}}, {"lot": "job-1", "place": "foundry"}),
            event("y", "yield", 3, {"used": [goods("ore", 10), goods("coal", 10)], "goods": [goods("plate", 10)], "final": True}, {"lot": "job-1"})])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99410, "cr asset:stock foundry plate": 590,
                              "unpriced:plate held:free foundry": 5, "unpriced:plate in:made foundry job-1": -5})

    def test_units_without_a_price_are_shared_over_the_uses(self):
        entries = self.book([
            START, event("a", "buy", 1, {"goods": [goods("ore", 6, 60)], "by": [CASH]}, {"place": "aurora"}),
            event("b", "gain", 1, {"how": "mined", "goods": [goods("ore", 4, None)]}, {"place": "aurora"}),
            event("u", "use", 2, {"goods": [goods("ore", 10)], "into": [{"as": "fuel", "purpose": "haul", "weight": "1"}, {"as": "aid", "purpose": "rescue", "weight": "1"}]}, {"place": "aurora"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99940, "cr expense:fuel aurora ore haul": 30, "cr expense:aid aurora ore rescue": 30,
            "unpriced:ore in:mined aurora": -4, "unpriced:ore out:used aurora haul": 2, "unpriced:ore out:given aurora rescue": 2})

    def test_goods_set_aside_are_as_unknown_as_the_pool_they_stay_in(self):
        entries = self.book([START, event("g", "gain", 1, {"how": "mined", "goods": [goods("plate", 10, None)]}, {"place": "aurora"}),
                             event("k", "begin", 2, {"as": "reserve", "goods": [goods("plate", 4)], "from": {"place": "aurora"}}, {"lot": "kept-1", "place": "aurora"}),
                             event("b", "buy", 3, {"goods": [goods("plate", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
                             event("s", "sell", 4, {"goods": [goods("plate", 4, 900)], "from": {"lot": "kept-1"}, "by": [CASH]}, {"place": "aurora", "party": "vega"})])
        self.expect(entries, {"unpriced:plate in:mined aurora": -10, "unpriced:plate held:free aurora": 8, "unpriced:plate out:sold aurora vega": 2})
        self.assertEqual(balances(entries)["cr expense:goods aurora plate vega"], 200)

    def test_a_stated_price_is_observed_and_a_shared_one_is_worked_out(self):
        stock = [START, event("b", "buy", 1, {"goods": [goods("ore", 1, 10), goods("gas", 1, 10)], "by": [CASH]}, {"place": "aurora"})]
        sold = lambda lines, **rest: {move["basis"] for move in self.book([*stock, event("s", "sell", 2, {"goods": lines, "by": [CASH], **rest}, {"place": "aurora"})])[-1]["moves"]
                                      if move["from"]["account"] == "revenue:goods"}
        self.assertEqual(sold([goods("ore", 1, 60), goods("gas", 1, 40)]), {"observed"})
        self.assertEqual(sold([goods("ore", 1), goods("gas", 1)], total="100"), {"allocated"})

    def test_a_run_that_cost_nothing_lands_unpriced_goods(self):
        entries = self.book([event("o", "begin", 1, {"as": "run"}, {"lot": "run-1"}),
                             event("y", "yield", 2, {"goods": [goods("ore", 9)], "final": True, "to": {"place": "foundry"}}, {"lot": "run-1"})])
        self.expect(entries, {"unpriced:ore held:free foundry": 9, "unpriced:ore in:mined foundry run-1": -9, "item:ore held:free foundry": 9,
                              "item:ore in:mined foundry run-1": -9})

    def test_an_asset_is_as_unknown_as_what_it_came_from(self):
        entries = self.book([event("o", "begin", 1, {"as": "run"}, {"lot": "run-1", "place": "quarry"}),
                             event("y", "yield", 2, {"how": "looted", "plant": [{"lot": "ship-9", "item": "scout", "place": "aurora"}], "final": True}, {"lot": "run-1"})])
        self.expect(entries, {"item:scout held:service aurora ship-9": 1, "item:scout in:looted aurora ship-9": -1,
                              "unpriced:scout held:service aurora ship-9": 1, "unpriced:scout in:looted aurora ship-9": -1})
        built = lambda blank: self.book([
            START, event("b", "buy", 1, {"goods": [goods("ore", 5 - blank, 50)], "by": [CASH]}, {"place": "aurora"}),
            *[event("g", "gain", 1, {"how": "mined", "goods": [goods("ore", blank, None)]}, {"place": "aurora"})][:blank],
            event("o", "begin", 2, {"as": "build"}, {"lot": "yard-1", "place": "aurora"}), event("u", "use", 3, {"goods": [goods("ore", 5)], "from": {"place": "aurora"}}, {"lot": "yard-1"}),
            event("y", "yield", 4, {"plant": [{"lot": "hut-1", "item": "hut"}], "final": True}, {"lot": "yard-1"})])
        self.expect(built(0), {"cr equity:opening": -100000, "cr asset:cash treasury": 99950, "cr asset:plant aurora hut hut-1": 50}, "cr", "unpriced:hut")
        self.expect(built(1), {"cr equity:opening": -100000, "cr asset:cash treasury": 99950, "cr asset:plant aurora hut hut-1": 50,
                               "unpriced:hut held:service aurora hut-1": 1, "unpriced:hut in:made aurora hut-1": -1})

    def test_selling_more_than_is_held_books_the_shortage(self):
        entries = self.book([
            START, event("b", "buy", 1, {"goods": [goods("ore", 4, 40)], "by": [CASH]}, {"place": "aurora"}),
            event("s", "sell", 2, {"goods": [goods("ore", 10, 500)], "by": [CASH]}, {"place": "aurora"})])
        self.expect(entries, {
            "item:ore in:bought aurora": -4, "item:ore in:found aurora": -6, "item:ore out:sold aurora": 10,
            "unpriced:ore in:found aurora": -6, "unpriced:ore out:sold aurora": 6, "cr equity:opening": -100000,
            "cr asset:cash treasury": 100460, "cr expense:goods aurora ore": 40, "cr revenue:goods aurora ore": -500})
        self.assertEqual({m["basis"] for m in entries[-1]["moves"] if m["from"]["account"] == "in:found"}, {"unexplained"})

    def test_paying_more_than_is_held_or_owed(self):
        entries = self.book([
            event("o", "open", 0, {"balances": [{**CASH, "amount": "100"}, {"as": "payable", "lot": "bill-1", "amount": "30"}]}),
            event("p", "pay", 1, {"from": [CASH], "to": [{"as": "payable", "lot": "bill-1", "amount": "150"}]})])
        self.expect(entries, {"cr equity:opening": -70, "cr equity:unidentified treasury": -50, "cr equity:unidentified bill-1": 120})
        self.assertEqual(sorted(open_items(entries).values()), [("found", 50), ("missing", 120)])

    def test_an_empty_till_is_the_doing_of_the_last_who_drew(self):
        few = event("o", "open", 0, {"balances": [{**CASH, "amount": "100"}]})
        fee = lambda name, amount: event(name, "spend", 1, {"by": [{**CASH, "amount": str(amount)}], "into": [{"as": "fee"}]})
        entries = self.book([few, fee("a", 105)])
        self.expect(entries, {"cr equity:opening": -100, "cr equity:unidentified treasury": -5, "cr expense:fee": 105})
        entries = self.book([few, fee("a", 60), fee("b", 60)])
        self.expect(entries, {"cr equity:opening": -100, "cr equity:unidentified treasury": -20, "cr expense:fee": 120})
        self.assertEqual(open_items(entries), {"b:1": ("found", 20)})

    def test_more_cash_is_missing_than_the_till_held(self):
        entries = self.book([event("o", "open", 0, {"balances": [{**CASH, "amount": "20"}]}),
                             event("g", "gap", 1, {"how": "missing", "cash": [{"place": "treasury", "amount": "50"}]})])
        self.expect(entries, {"cr equity:opening": -20, "cr equity:unidentified treasury": 20})
        self.assertEqual(open_items(entries), {"g:0": ("missing", 50), "g:1": ("found", 30)})

    def test_counts_book_the_difference_and_remember_it(self):
        base = [START, event("b", "buy", 1, {"goods": [goods("ore", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
                event("c", "count", 2, {"goods": [goods("ore", 7)], "cash": [{"place": "treasury", "amount": "99040"}]}, {"place": "aurora"})]
        entries = self.book(base)
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99040, "cr asset:stock aurora ore": 700,
            "cr equity:unidentified aurora ore": 300, "cr equity:unidentified treasury": -40, "cr memo:counted treasury": 99040,
            "cr memo:contra": -99040})
        self.expect(entries, {
            "item:ore in:bought aurora": -10, "item:ore held:free aurora": 7, "item:ore out:missing aurora": 3, "item:ore memo:counted aurora ore": 7,
            "item:ore memo:contra": -7, "count memo:counted aurora ore": 1, "count memo:counted treasury": 1, "count memo:contra": -2})
        entries = self.book(base + [
            event("d", "count", 3, {"goods": [goods("ore", None)]}, {"place": "aurora"}),
            event("e", "count", 4, {"goods": [goods("ore", 9)]}, {"place": "aurora"})])
        cells = balances(entries, {"item:ore", "unpriced:ore", "count"})
        self.assertEqual(cells["item:ore held:free aurora"], 9)
        self.assertEqual(cells["unpriced:ore held:free aurora"], 2)
        self.assertEqual(cells["item:ore memo:counted aurora ore"], 9)
        self.assertEqual(cells["count memo:counted aurora ore"], 2)
        self.assertNotIn("count memo:unknown aurora ore", cells)
        cells = balances(self.book(base + [event("f", "count", 3, {"goods": [goods("ore", 5)]}, {"place": "aurora"})]), {"item:ore", "count"})
        self.assertEqual((cells["item:ore out:missing aurora"], cells["item:ore memo:counted aurora ore"], cells["count memo:counted aurora ore"]), (5, 5, 2))

    def test_a_count_that_agrees_still_leaves_a_mark(self):
        rows = [START, event("c", "count", 2, {"cash": [{"place": "treasury", "amount": "100000"}]}),
                event("d", "count", 3, {"cash": [{"place": "treasury", "amount": "100000"}]})]
        entries = self.book(rows)
        self.assertEqual([e["id"] for e in entries], ["start", "c", "d"])
        self.assertEqual(open_items(entries), {})
        self.expect(entries, {"count memo:counted treasury": 2, "count memo:contra": -2})

    def test_what_was_counted_stays_when_its_lot_is_over(self):
        place, look = {"place": "aurora"}, lambda item, lot, units=1: event("n", "count", 5, {"goods": [goods(item, units, lot=lot)]}, {"place": "aurora"})
        shut = lambda lot, **data: event("m", "close", 9, data, {"lot": lot})
        ask = [event("w", "gain", 1, {"how": "mined", "goods": [goods("water", 5, None)]}, place),
               event("i", "begin", 2, {"as": "ask", "goods": [goods("water", 5)], "from": place}, {**place, "lot": "ask-1", "purpose": "guest-water"})]
        berth = event("i", "begin", 1, {"as": "right", "cash": [{"place": "treasury", "amount": "400"}]}, {**place, "lot": "berth-1", "party": "empire"})
        ship = event("i", "begin", 1, {"as": "plant", "goods": [goods("hauler", 1)]}, {**place, "lot": "ship-1"})
        over = {"into": [{"as": "other"}]}
        for item, lot, units, rows in (("water", "ask-1", 5, [*ask, look("water", "ask-1", 5), shut("ask-1", to=place)]),
                                       ("berth", "berth-1", None, [berth, look("berth", "berth-1"), shut("berth-1", **over)]),
                                       ("hauler", "ship-1", 1, [ship, look("hauler", "ship-1"), shut("ship-1", **over)])):
            with self.subTest(lot=lot):
                entries = self.book([START, *rows])
                self.assertEqual(entries[-1]["id"], "m")
                self.expect(entries, {f"count memo:counted aurora {item} {lot}": 1, f"count memo:contra {lot}": -1}, "count")
                counted = {key: value for key, value in balances(entries, {f"item:{item}"}).items() if "memo:" in key}
                self.assertEqual(counted, {f"item:{item} memo:counted aurora {item} {lot}": units, f"item:{item} memo:contra {lot}": -units} if units else {})

    def test_what_is_set_aside_is_counted_like_a_purse(self):
        place = {"place": "foundry"}
        rows = [START, event("b", "buy", 1, {"goods": [goods("ore", 40, 4000)], "by": [CASH]}, place),
                *(event(f"o-{word}", "begin", 2, {"as": word, "goods": [goods("ore", 10)], "from": place, **({"cash": [{"place": "treasury", "amount": "700"}]} if word != "ask" else {})},
                        {**place, "lot": f"{word}-1"}) for word in ("ask", "job", "reserve", "contract"))]
        count = lambda word, units, amount: event("n", "count", 5, {"goods": [goods("ore", units, lot=f"{word}-1")], **({"cash": [{"lot": f"{word}-1", "amount": str(amount)}]} if word != "ask" else {})})
        for word, units, amount in (("ask", 0, 0), ("ask", 7, 0), ("job", 9, 700), ("job", 10, 0), ("reserve", 10, 700), ("reserve", 4, 650), ("contract", 0, 0), ("contract", 10, 800)):
            with self.subTest(held_by=word, units=units, amount=amount):
                before, after = (balances(self.book(some)) for some in (rows, [*rows, count(word, units, amount)]))
                lost = 0 if word == "ask" else 700 - amount
                changed = {key: after.get(key, 0) - before.get(key, 0) for key in sorted({*before, *after}) if after.get(key, 0) != before.get(key, 0) and "memo:" not in key}
                goods_gone = {"cr asset:stock foundry ore": -100 * (10 - units), f"cr equity:unidentified foundry ore {word}-1": 100 * (10 - units),
                              f"item:ore held:reserved foundry {word}-1": units - 10, f"item:ore out:missing foundry {word}-1": 10 - units} if units < 10 else {}
                self.assertEqual(changed, {**goods_gone, **({f"cr asset:restricted foundry {word}-1": -lost, f"cr equity:unidentified foundry {word}-1": lost} if lost else {})})
                marks = {key: amount for key, amount in after.items() if "memo:counted" in key}
                self.assertEqual(marks, {f"count memo:counted foundry ore {word}-1": 1, **({f"item:ore memo:counted foundry ore {word}-1": units} if units else {}),
                                         **({f"count memo:counted foundry {word}-1": 1} if word != "ask" else {}), **({f"cr memo:counted foundry {word}-1": amount} if amount else {})})

    def test_a_count_without_a_record_checks_nothing(self):
        count = lambda amount, evidence: event("c", "count", 2, {"cash": [{"place": "treasury", "amount": amount}]}, evidence=evidence)
        for amount, evidence, missing, basis in (("100000", False, 0, "asserted"), ("96000", False, 4000, "asserted"), ("96000", True, 4000, "observed")):
            with self.subTest(counted=amount, evidence=evidence):
                entry = self.book([START, count(amount, evidence)])[-1]
                self.assertEqual(bool(entry["evidence"]), evidence)
                self.assertEqual([(move["unit"], code(move["to"]), move["amount"], move["basis"]) for move in entry["moves"]], [
                    *[("cr", "equity:unidentified", str(missing), "unexplained")] * bool(missing), ("count", "memo:counted", "1", basis), ("cr", "memo:counted", amount, basis)])

    def test_unexplained_cash_is_explained_in_part_and_in_full(self):
        rows = [START, event("up", "gap", 5, {"how": "found", "cash": [{"place": "treasury", "amount": "500"}]}),
                event("down", "gap", 6, {"how": "missing", "cash": [{"place": "treasury", "amount": "90"}]}),
                event("s", "earn", 5, {"services": [{"as": "berth"}], "by": [{"as": "gap", "of": "up", "place": "treasury", "amount": "300"}]},
                      {"place": "aurora", "party": "guest-1"}, known=50),
                event("f", "spend", 6, {"by": [{"as": "gap", "of": "down", "place": "treasury", "amount": "90"}], "into": [{"as": "fee"}]}, known=50)]
        entries = self.book(rows)
        self.assertEqual(open_items(entries), {"up:0": ("found", 200)})
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 100410, "cr equity:unidentified treasury": -200,
                              "cr revenue:service:berth aurora guest-1": -300, "cr expense:fee": 90})
        rows.append(event("t", "collect", 5, {"from": [{"as": "contributed"}], "to": [{"as": "gap", "of": "up", "place": "treasury", "amount": "200"}]},
                          {"party": "pilot-9"}, known=60))
        self.refuse(rows, "A collection brings cash in")
        rows[-1] = event("t", "apply", 5, {"from": [{"as": "contributed"}], "to": [{"as": "gap", "of": "up", "place": "treasury", "amount": "200"}]},
                         {"party": "pilot-9"}, known=60)
        self.assertEqual(open_items(self.book(rows)), {})

    def test_a_cause_from_before_takes_the_place_of_a_stated_gap(self):
        up = lambda amount, **rest: event("up2" if rest else "up", "gap", 5, {"how": "found", "cash": [{"place": "treasury", "amount": str(amount)}]}, **rest)
        paid = event("s", "earn", 3, {"services": [{"as": "berth"}], "by": [{**CASH, "amount": "300"}]}, {"place": "aurora", "party": "guest-1"}, known=9)
        entries = self.book([START, up(500), paid, up(200, known=9, revision=2, corrects="up")])
        self.assertEqual(open_items(entries), {"up:0": ("found", 200)})
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 100500, "cr equity:unidentified treasury": -200, "cr revenue:service:berth aurora guest-1": -300})
        paid["data"]["by"][0]["amount"] = "500"
        entries = self.book([START, up(500), paid, event("no", "void", 5, {}, known=9, revision=2, corrects="up")])
        self.assertEqual(open_items(entries), {})
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 100500, "cr revenue:service:berth aurora guest-1": -500})

    def test_two_gaps_that_were_one_own_transfer(self):
        entries = self.book([
            START, event("down", "gap", 5, {"how": "missing", "cash": [{"place": "treasury", "amount": "500"}]}),
            event("up", "gap", 5, {"how": "found", "cash": [{"place": "aurora", "amount": "500"}]}),
            event("t", "apply", 5, {"from": [{"as": "gap", "of": "down", "place": "treasury", "amount": "500"}],
                                    "to": [{"as": "gap", "of": "up", "place": "aurora"}]}, known=9)])
        self.assertEqual(open_items(entries), {})
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99500, "cr asset:cash aurora": 500})

    def test_two_gaps_of_different_days_are_joined_at_the_later_one(self):
        down = lambda time: event("down", "gap", time, {"how": "missing", "cash": [{"place": "treasury", "amount": "500"}]})
        up = lambda time: event("up", "gap", time, {"how": "found", "cash": [{"place": "aurora", "amount": "500"}]})
        joined = lambda time: event("t", "apply", time, {"from": [{"as": "gap", "of": "down", "place": "treasury", "amount": "500"}],
                                                         "to": [{"as": "gap", "of": "up", "place": "aurora"}]}, known=9)
        for first, last, later in ((down(3), up(5), "up"), (up(3), down(5), "down")):
            entries = self.book([START, first, last, joined(5)])
            self.assertEqual(open_items(entries), {})
            self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99500, "cr asset:cash aurora": 500})
            self.refuse([START, first, last, joined(3)], f"t: This happened before {later}. Write it without of")
            self.refuse([START, first, last, joined(6)], f"t: A later event cannot explain {later}. Give it the time of {later}")

    def test_giving_up_may_come_later_but_a_cause_may_not(self):
        at = {"place": "aurora"}
        gap = lambda amount: [{"as": "gap", "of": "down", "place": "treasury", "amount": str(amount)}]
        rows = [
            START, event("b", "buy", 1, {"goods": [goods("ore", 10, 1000)], "by": [CASH]}, at),
            event("down", "gap", 2, {"how": "missing", "cash": [{"place": "treasury", "amount": "90"}]}),
            event("hole", "gap", 2, {"how": "missing", "goods": [goods("ore", 4)]}, at)]
        entries = self.book([
            *rows, event("g", "spend", 9, {"by": gap(90), "into": [{"as": "shrinkage"}]}),
            event("h", "lose", 9, {"cause": "shrinkage", "goods": [goods("ore", 4, of="hole")]}, at)])
        self.assertEqual(open_items(entries), {})
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 98910, "cr asset:stock aurora ore": 600,
                              "cr expense:shrinkage": 90, "cr expense:shrinkage aurora ore": 400})
        self.expect(entries, {"item:ore in:bought aurora": -10, "item:ore held:free aurora": 6, "item:ore out:lost aurora": 4})
        hole = {"account": "equity:unidentified", "place": "treasury"}
        post = lambda account, amount=90: event("g", "post", 9, {"moves": [{"unit": "cr", "amount": str(amount), "from": hole, "to": {"account": account}, "of": "down"}]})
        self.expect(self.book([*rows[:3], post("expense:shrinkage")]), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 98910, "cr asset:stock aurora ore": 1000, "cr expense:shrinkage": 90})
        for late in (event("g", "spend", 9, {"by": gap(90), "into": [{"as": "fee"}]}),
                     event("g", "spend", 9, {"by": gap(90), "into": [{"as": "shrinkage", "amount": "40"}, {"as": "fee", "amount": "50"}]}),
                     event("g", "lose", 9, {"cause": "raid", "goods": [goods("ore", 4, of="hole")]}, at),
                     event("g", "move", 9, {"goods": [goods("ore", 4, of="hole")], "to": {"place": "borealis"}}, at),
                     event("g", "buy", 9, {"goods": [goods("gas", 2)], "give": [goods("ore", 4, of="hole")]}, at),
                     post("expense:fee")):
            self.refuse([*rows, late], "g: A later event cannot explain ")

    def test_only_a_record_explains_a_line(self):
        at, thing = {"place": "aurora"}, {"plant": [{"lot": "ship-1"}]}
        rows = [START, event("b", "buy", 1, {"goods": [goods("ore", 10, 1000)], "plant": [{"lot": "ship-1", "item": "hauler", "amount": "9000", "life": {"in": "jumps", "units": "9"}}], "by": [CASH]}, at),
                event("hole", "gap", 2, {"how": "missing", "goods": [goods("ore", 4), goods("hauler", 1, lot="ship-1")], "cash": [{"place": "treasury", "amount": "90"}]}, at),
                event("more", "gap", 2, {"how": "found", "goods": [goods("gas", 3)], "cash": [{"place": "aurora", "amount": "50"}]}, at)]
        ore, ship, cash, more = ("missing", 400), ("missing", 9000), ("missing", 90), ("found", 50)
        self.assertEqual(sorted(open_items(self.book(rows)).values()), sorted([ore, ship, cash, more]))
        line = lambda of, place, amount: {"as": "gap", "of": of, "place": place, "amount": str(amount)}
        hole = {"goods": [goods("ore", 4, of="hole")]}
        free = lambda account: {"moves": [{"unit": "cr", "amount": "90", "from": {"account": "equity:unidentified", "place": "treasury"}, "to": {"account": account}, "of": "hole"}]}
        why, back = "x: Only a record explains {}. Name a receipt in evidence", "x: ship-1 is missing since hole. Only a record brings it back. Name a receipt in evidence"
        for name, kind, time, data, own, said, left in (
                ("a cost", "spend", 2, {"by": [line("hole", "treasury", 90)], "into": [{"as": "fee"}]}, {}, why.format("hole"), [ore, ship, more]),
                ("a cost, and the rest given up", "spend", 2, {"by": [line("hole", "treasury", 90)], "into": [{"as": "shrinkage", "amount": "40"}, {"as": "fee", "amount": "50"}]}, {}, why.format("hole"), [ore, ship, more]),
                ("income", "earn", 2, {"services": [{"as": "berth"}], "by": [line("more", "aurora", 50)]}, at, why.format("more"), [ore, ship, cash]),
                ("a raid", "lose", 2, {"cause": "raid", **hole}, at, why.format("hole"), [ship, cash, more]),
                ("a use", "use", 2, {**hole, "into": [{"as": "upkeep"}]}, at, why.format("hole"), [ship, cash, more]),
                ("a way", "move", 2, {**hole, "to": {"place": "borealis"}}, at, why.format("hole"), [ship, cash, more]),
                ("a purchase", "buy", 2, {"goods": [goods("gas", 3, 60, of="more")], "by": [CASH]}, at, why.format("more"), [ore, ship, cash, more]),
                ("a free move", "post", 2, free("expense:fee"), {}, why.format("hole"), [ore, ship, more]),
                ("a flight", "wear", 5, {"units": "2", "into": [{"as": "wear"}]}, {"lot": "ship-1"}, back, [ore, cash, more]),
                ("a trip", "begin", 5, {"as": "run", "with": "ship-1"}, {"lot": "trip-1", **at}, back, [ore, cash, more]),
                ("a look", "count", 5, {"goods": [goods("hauler", 1, lot="ship-1")]}, at, back, [ore, cash, more]),
                ("a look into the hold", "count", 5, {"goods": [goods("ore", 2, lot="ship-1")]}, {}, back, [ore, cash, more]),
                ("a ship found", "gap", 5, {"how": "found", "goods": [goods("hauler", 1, lot="ship-1")]}, at, back, [ore, cash, more]),
                ("a sale of the ship", "sell", 5, {"plant": [{"lot": "ship-1", "amount": "9500"}], "by": [CASH]}, {"party": "vega"}, back, [ore, cash, more]),
                ("the loss of the ship", "lose", 5, {"cause": "raid", **thing}, {}, back, [ore, cash, more])):
            with self.subTest(what=name):
                told = lambda said=None, **rest: [*rows, event("x", kind, time, {**data, **({"basis": said} if said else {})}, own, known=9, **rest)]
                self.refuse(told(evidence=False), said)
                self.refuse(told("asserted"), said)
                self.assertEqual(sorted(open_items(self.book(told())).values()), sorted(left))
        said = free("expense:fee")
        said["moves"][0]["basis"] = "asserted"
        self.refuse([*rows, event("x", "post", 2, said, known=9)], why.format("hole"))
        for name, kind, data, own, left, cost, units in (
                ("goods", "lose", {"cause": "shrinkage", **hole}, at, [ship, cash, more], 400, 4), ("goods, in another way", "use", {**hole, "into": [{"as": "shrinkage"}]}, at, [ship, cash, more], 400, 4),
                ("money", "spend", {"by": [line("hole", "treasury", 90)], "into": [{"as": "shrinkage"}]}, {}, [ore, ship, more], 90, 0), ("money, freely", "post", free("expense:shrinkage"), {}, [ore, ship, more], 90, 0),
                ("the ship", "lose", {"cause": "shrinkage", **thing}, {}, [ore, cash, more], 9000, 1), ("the ship, in another way", "close", {"into": [{"as": "shrinkage"}]}, {"lot": "ship-1"}, [ore, cash, more], 9000, 1)):
            for proof in (False, True):
                with self.subTest(given_up=name, record=proof):
                    entries = self.book([*rows, event("x", kind, 5, data, own, evidence=proof)])
                    self.assertEqual(sorted(open_items(entries).values()), sorted(left))
                    total = lambda unit, account: sum(value for key, value in balances(entries).items() if key.startswith(unit) and f" {account}" in key)
                    self.assertEqual((total("cr", "expense:"), total("cr", "expense:shrinkage"), total("item:", "out:lost")), (cost, cost, units))

    def test_only_a_record_shows_a_loss(self):
        at = {"place": "aurora"}
        rows = [START, event("b", "buy", 1, {"goods": [goods("ore", 10, 1000)], "plant": [{"lot": "ship-1", "item": "hauler", "amount": "9000"}], "by": [CASH]}, at),
                event("g", "gain", 1, {"how": "given", "goods": [goods("sand", 4, None)]}, {**at, "party": "vega"}),
                event("c", "begin", 1, {"as": "custody", "goods": [goods("glass", 6)]}, {"lot": "crate-1", **at, "party": "vega"})]
        total = lambda entries, unit, account: sum(value for key, value in balances(entries).items() if key.startswith(unit) and f" {account}" in key)
        free = lambda **rest: {"moves": [{"unit": "cr", "amount": "90", "from": {"account": "asset:cash", "place": "treasury"}, "to": {"account": "expense:loss:raid"}, **rest}]}
        why = "x: Only a record shows a loss. Write a gap, or name a receipt in evidence"
        told = lambda kind, data, own, said=None, **rest: [*rows, event("x", kind, 5, {**data, **({"basis": said} if said else {})}, own, **rest)]
        ore, ship, money = [goods("ore", 4)], [goods("hauler", 1, lot="ship-1")], [{"place": "treasury", "amount": "90"}]
        for name, kind, data, own, cost, gap in (
                ("goods", "lose", {"cause": "raid", "goods": ore}, at, 400, {"goods": ore}),
                ("goods without a price", "lose", {"cause": "raid", "goods": [goods("sand", 2)]}, at, 0, None),
                ("a ship", "lose", {"cause": "raid", "plant": [{"lot": "ship-1"}]}, {}, 9000, {"goods": ship}),
                ("money", "lose", {"cause": "theft", "cash": money}, {}, 90, {"cash": money}),
                ("goods, in another way", "use", {"goods": ore, "into": [{"as": "loss:raid"}]}, at, 400, {"goods": ore}),
                ("a ship, in another way", "close", {"into": [{"as": "loss"}]}, {"lot": "ship-1"}, 9000, {"goods": ship}),
                ("money, in another way", "spend", {"by": [{**CASH, "amount": "90"}], "into": [{"as": "loss:theft"}]}, {}, 90, {"cash": money}),
                ("money, freely", "post", free(), {}, 90, {"cash": money}),
                ("a part of a bill", "sell", {"goods": [goods("ore", 1, 500)], "charges": [{"as": "fee", "amount": "10"}, {"as": "loss", "amount": "20"}], "by": [CASH]}, {**at, "party": "vega"}, 20, None)):
            with self.subTest(lost=name):
                self.refuse(told(kind, data, own, evidence=False), why)
                self.refuse(told(kind, data, own, "asserted"), why)
                self.assertEqual(total(self.book(told(kind, data, own)), "cr", "expense:loss"), cost)
                if gap:
                    entries = self.book(told("gap", {"how": "missing", **gap}, at, evidence=False))
                    self.assertEqual((total(entries, "cr", "expense:"), list(open_items(entries).values())), (0, [("missing", cost)]))
        self.refuse(told("post", free(basis="asserted"), {}), why)
        for cause in ("raid", "shrinkage"):
            theirs = {"cause": cause, "goods": [goods("glass", 2, lot="crate-1")]}
            for said, proof in ((None, False), ("asserted", True)):
                self.refuse(told("lose", theirs, at, said, evidence=proof), "x: Goods of others stay owed until a record shows what became of them. Name a receipt in evidence")
            entries = self.book(told("lose", theirs, at))
            self.assertEqual([total(entries, "item:glass", account) for account in ("held:custody", "custody:owner", "out:lost")], [4, -4, 0])

    def test_what_only_a_record_can_show(self):
        at, away, friend = {"place": "aurora"}, {"place": "borealis"}, {"place": "aurora", "party": "pilot-5"}
        own = event("own", "open", 0, {"goods": [goods("ore", 10, 1000)]}, at)
        begin = lambda shell, name, **data: event(f"b-{name}", "begin", 1, {"as": shell, **data}, {"lot": name, **at, "party": "vega"})
        ore, some = {"goods": [goods("ore", 6)], "from": at}, {"cash": [{"place": "treasury", "amount": "500"}]}
        till = lambda lot, units, to: {"cash": [{"lot": lot, "to": to, "amount": str(units)}]}
        parcel, trip = begin("parcel", "crate-1", **ore), begin("run", "trip-1", **ore)
        bid, ask, job, glass = begin("bid", "bid-1", **some), begin("ask", "ask-1", **ore), begin("job", "job-1", **ore), begin("custody", "theirs-1", goods=[goods("glass", 6)])
        deal, cover = begin("contract", "deal-1", committed="900", promised="400", goods=ore["goods"], **{"from": at}), begin("claim", "claim-1", claimed="900", exposed="300")
        loan = event("l", "collect", 1, {"from": [{"as": "borrowed", "lot": "loan-1", "amount": "2000"}], "to": [{"as": "cash", "place": "treasury"}]}, {"party": "vega"})
        ship = event("s", "open", 0, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "8000"}]}, at)
        bound = event("p", "amend", 1, {"pledged": ["ship-1"]}, {"lot": "loan-1"})
        free = lambda account, to, amount: {"moves": [{"unit": "cr", "amount": str(amount), "from": {"account": account, "lot": "bid-1"}, "to": {"account": to, "place": "treasury"}}]}
        paid, theirs, back, right, come, held, duty = (f"x: {why}Name a receipt in evidence" if why.endswith(". ") else f"x: {why}name a receipt in evidence" for why in (
            "Only a record shows what an owner paid for this. Write null, or ", "Only a record shows that goods belong to others. Write a gap, or ",
            "Goods of others stay owed until a record shows what became of them. ", "Only a record shows that a right lasts. Spend its price, or ", "Only a record shows that goods have arrived. ",
            "Only a record releases what an order, a contract or a job holds. ", "Only a record ends a duty. "))

        def sums(old, new, cells):
            then, now = ({cell: sum(amount for key, amount in balances(self.book(rows)).items() if set(cell.split()) <= set(key.split())) for cell in cells} for rows in (old, new))
            self.assertEqual([cell for cell in cells if then[cell] == now[cell]], [])
            return now

        for name, before, kind, data, where, why, wanted in (
                ("goods an owner brings", [], "gain", {"how": "contributed", "goods": [goods("gas", 4, 300)]}, friend, paid, {"cr equity:contributed pilot-5": -300, "cr asset:stock aurora gas": 300}),
                ("a ship an owner brings", [], "gain", {"how": "contributed", "plant": [{"lot": "ship-9", "item": "scout", "amount": "700"}]}, friend, paid,
                 {"cr equity:contributed pilot-5": -700, "cr asset:plant aurora scout ship-9": 700}),
                ("goods of others", [], "begin", {"as": "custody", "goods": [goods("glass", 6)]}, {"lot": "theirs-1", "party": "vega", **at}, theirs, {"item:glass held:custody theirs-1": 6}),
                ("more goods of others", [glass], "move", {"goods": [goods("glass", 2)], "to": {"lot": "theirs-1"}}, {}, theirs, {"item:glass held:custody theirs-1": 8}),
                ("all of them go back", [glass], "close", {}, {"lot": "theirs-1"}, back, {"item:glass held:custody theirs-1": 0}),
                ("some of them go back", [glass], "move", {"goods": [goods("glass", 2, lot="theirs-1")]}, at, back, {"item:glass held:custody theirs-1": 4}),
                ("a right", [], "begin", {"as": "right", "life": {"in": "days", "units": "30"}, **some}, {"lot": "berth-1", "party": "vega", **at}, right, {"cr asset:right berth-1": 500}),
                ("a parcel comes to its end", [parcel], "close", {"to": away}, {"lot": "crate-1"}, come, {"item:ore held:free borealis": 6}),
                ("a parcel lands", [parcel], "yield", {"how": "landed", "goods": [goods("ore", 2)], "to": away, "left": "9"}, {"lot": "crate-1"}, come, {"item:ore held:free borealis": 2, "item:ore held:away crate-1": 4}),
                ("a trip lands", [trip], "yield", {"how": "landed", "goods": [goods("ore", 6)], "to": away, "final": True}, {"lot": "trip-1"}, come, {"item:ore held:free borealis": 6}),
                ("goods leave a trip", [trip], "move", {"goods": [goods("ore", 2)], "from": {"lot": "trip-1"}, "to": away}, {}, come, {"item:ore held:free borealis": 2}),
                ("goods come from a trip into a job", [trip, begin("job", "job-2")], "move", {"goods": [goods("ore", 2)], "from": {"lot": "trip-1"}, "to": {"lot": "job-2"}}, {}, come,
                 {"item:ore held:reserved job-2": 2}),
                ("an order ends", [bid], "close", {"cash": [{"place": "treasury"}]}, {"lot": "bid-1"}, held, {"cr asset:cash treasury": 100000}),
                ("an order gets smaller", [bid], "move", till("bid-1", 200, {"place": "treasury"}), {}, held, {"cr asset:cash treasury": 99700, "cr asset:restricted bid-1": 300}),
                ("an order pays for another one", [bid, begin("bid", "bid-2")], "move", till("bid-1", 200, {"lot": "bid-2"}), {}, held, {"cr asset:restricted bid-1": 300, "cr asset:restricted bid-2": 200}),
                ("an order ends in a free move", [bid], "post", free("asset:restricted", "asset:cash", 500), at, held, {"cr asset:cash treasury": 100000}),
                ("an offer ends", [ask], "close", {"to": at}, {"lot": "ask-1"}, held, {"item:ore held:free aurora": 10}),
                ("a job is called off", [job], "close", {"to": at}, {"lot": "job-1"}, held, {"item:ore held:free aurora": 10}),
                ("goods for a job go on a trip", [job], "begin", {"as": "run", "goods": [goods("ore", 6)], "from": {"lot": "job-1"}}, {"lot": "trip-2", **at}, held, {"item:ore held:transit trip-2": 6}),
                ("a contract ends", [begin("contract", "deal-2")], "close", {}, {"lot": "deal-2"}, duty, {"count memo:open:contract deal-2": 0}),
                ("a contract with goods ends", [deal], "close", {"to": at}, {"lot": "deal-1"}, held, {"item:ore held:free aurora": 10, "cr memo:committed deal-1": 0}),
                ("less is due", [deal], "amend", {"committed": "300"}, {"lot": "deal-1"}, duty, {"cr memo:committed deal-1": 300}),
                ("less is promised", [deal], "amend", {"promised": "100"}, {"lot": "deal-1"}, duty, {"cr memo:promised deal-1": 100}),
                ("less is at stake", [cover], "amend", {"exposed": "100"}, {"lot": "claim-1"}, duty, {"cr memo:exposed claim-1": 100}),
                ("a pledge ends", [ship, loan, bound], "amend", {"pledged": []}, {"lot": "loan-1"}, duty, {"count memo:exposed:pledge:loan-1 ship-1": 0})):
            with self.subTest(says=name):
                told = lambda said=None, **rest: [START, own, *before, event("x", kind, 5, {**data, **({"basis": said} if said else {})}, where, **rest)]
                self.refuse(told(evidence=False), why)
                self.refuse(told("asserted"), why)
                self.assertEqual(sums([START, own, *before], told(), wanted), wanted)
        said = free("asset:restricted", "asset:cash", 500)
        said["moves"][0]["basis"] = "asserted"
        self.refuse([START, own, bid, event("x", "post", 5, said, at)], held)
        kept = begin("reserve", "kept-1", **ore, **some)
        for name, before, kind, data, where, wanted in (
                ("what an owner brings, at no price", [], "gain", {"how": "contributed", "goods": [goods("gas", 4, None)]}, friend, {"unpriced:gas held:free aurora": 4}),
                ("goods that may belong to others", [], "gap", {"how": "found", "goods": [goods("glass", 6)]}, at, {"item:glass held:free aurora": 6, "unpriced:glass held:free aurora": 6}),
                ("the price of a right", [], "spend", {"by": [{**CASH, "amount": "500"}], "into": [{"as": "fee"}]}, at, {"cr asset:cash treasury": 99500, "cr expense:fee aurora": 500}),
                ("what is kept for a purpose", [kept], "close", {"to": at, "cash": [{"place": "treasury"}]}, {"lot": "kept-1"}, {"cr asset:cash treasury": 100000, "item:ore held:free aurora": 10}),
                ("a trip goes on with what it carries", [trip, begin("run", "trip-3")], "move", {"goods": [goods("ore", 6)], "from": {"lot": "trip-1"}, "to": {"lot": "trip-3"}}, {}, {"item:ore held:transit trip-3": 6}),
                ("a job may cost less", [begin("job", "job-3", committed="900")], "amend", {"committed": "300"}, {"lot": "job-3"}, {"cr memo:committed job-3": 300}),
                ("a job may cost more", [begin("job", "job-3", committed="900")], "amend", {"committed": "1300"}, {"lot": "job-3"}, {"cr memo:committed job-3": 1300}),
                ("more is due", [deal], "amend", {"committed": "1300"}, {"lot": "deal-1"}, {"cr memo:committed deal-1": 1300}),
                ("others owe less", [cover], "amend", {"claimed": "300"}, {"lot": "claim-1"}, {"cr memo:claimed claim-1": 300}),
                ("goods come back that were sold", [event("w", "sell", 2, {"goods": [goods("ore", 4, 500)], "by": [CASH]}, friend)], "buy", {"goods": [goods("ore", 4, 500)], "by": [CASH]}, friend,
                 {"cr asset:cash treasury": 100000, "item:ore held:free aurora": 10})):
            with self.subTest(word_is_enough=name):
                self.assertEqual(sums([START, own, *before], [START, own, *before, event("x", kind, 5, data, where, evidence=False)], wanted), wanted)

    def test_what_is_there_when_the_books_begin_needs_no_record_of_its_own(self):
        at = {"place": "aurora", "party": "vega"}
        start = event("start", "open", 5, {"balances": [{"as": "cash", "place": "treasury", "amount": "900"}, {"as": "right", "lot": "berth-1", "amount": "60"}]}, evidence=False)
        theirs = lambda time: event("c", "begin", time, {"as": "custody", "goods": [goods("glass", 6)]}, {"lot": "crate-1", **at}, evidence=False)
        berth = lambda time: event("r", "begin", time, {"as": "right", "life": {"in": "days", "units": "30"}}, {"lot": "berth-1", **at}, evidence=False)
        books = self.book([start, theirs(5), berth(5)])
        self.expect(books, {"cr equity:opening": -960, "cr asset:cash treasury": 900, "cr asset:right berth-1 vega": 60})
        self.expect(books, {"item:glass custody:owner aurora crate-1 vega": -6, "item:glass held:custody aurora crate-1 vega": 6})
        self.assertEqual({move["basis"] for entry in books for move in entry["moves"] if move["unit"] in ("cr", "item:glass")}, {"asserted"})
        older = event("o", "spend", 2, {"by": [{**CASH, "amount": "9"}], "into": [{"as": "fee"}]}, known=9)
        others, right = "c: Only a record shows that goods belong to others.", "r: Only a record shows that a right lasts."
        robbed = event("x", "lose", 5, {"cause": "theft", "cash": [{"place": "treasury", "amount": "90"}]}, evidence=False)
        for rows, why in (([start, theirs(6)], others), ([start, berth(6)], right), ([start, theirs(5), older], others), ([start, berth(5), older], right), ([start, robbed], "x: Only a record shows a loss.")):
            self.refuse(rows, why)

    def test_a_line_that_was_given_up_too_early_is_explained_after_all(self):
        at, till = {"place": "aurora"}, {"as": "gap", "of": "down", "place": "treasury"}
        bought = event("b", "buy", 1, {"goods": [goods("ore", 10, 1000)], "plant": [{"lot": "ship-1", "item": "hauler", "amount": "9000"}], "by": [CASH]}, at)
        ship = lambda name, time, units, **rest: event(name, "count", time, {"goods": [goods("hauler", units, lot="ship-1")]}, at, **rest)
        base = {"cr equity:opening": -100000, "cr asset:cash treasury": 90000, "cr asset:stock aurora ore": 1000, "cr asset:plant aurora hauler ship-1": 9000}
        for name, amount, gap, given_up, cause, wanted, left in (
                ("goods", 300, event("down", "gap", 2, {"how": "missing", "goods": [goods("ore", 4)]}, at),
                 event("h", "lose", 9, {"cause": "shrinkage", "goods": [goods("ore", 4, of="down")]}, at),
                 event("u", "use", 2, {"goods": [goods("ore", 3, of="down")], "into": [{"as": "upkeep"}]}, at, known=11),
                 {"cr asset:stock aurora ore": 600, "cr expense:upkeep aurora ore": 300, "cr equity:unidentified aurora ore": 100}, [("missing", 100)]),
                ("money", 90, event("down", "gap", 2, {"how": "missing", "cash": [{"place": "treasury", "amount": "90"}]}),
                 event("h", "spend", 9, {"by": [{**till, "amount": "90"}], "into": [{"as": "shrinkage"}]}),
                 event("u", "spend", 2, {"by": [{**till, "amount": "90"}], "into": [{"as": "fee"}]}, known=11),
                 {"cr asset:cash treasury": 89910, "cr expense:fee": 90}, []),
                ("a ship", 9000, ship("down", 2, 0), event("h", "lose", 9, {"cause": "shrinkage", "plant": [{"lot": "ship-1"}]}),
                 event("u", "move", 4, {"plant": [{"lot": "ship-1"}], "to": {"place": "borealis"}}, known=11),
                 {"cr asset:plant aurora hauler ship-1": None, "cr asset:plant borealis hauler ship-1": 9000}, [])):
            with self.subTest(what=name):
                taken_back = event("no", "void", 9, {}, known=10, revision=2, corrects="h")
                rows = [START, bought, gap, given_up, taken_back, cause]
                entries = self.book(rows)
                self.expect(entries, {key: value for key, value in {**base, **wanted}.items() if value is not None})
                self.assertEqual(list(open_items(entries).values()), left)
                joined = entries[-1]
                self.assertEqual((joined["id"], joined["evidence"], [int(move["amount"]) for move in joined["moves"]]), ("no/r3", behind("u"), [amount, amount]))
                before = self.raw(rows[:-1])
                self.assertEqual(before + self.raw(rows, prior=before), lines(entries).replace(" ", ""))
                at_once = self.book([*rows[:4], {**taken_back, "admittedMs": "11"}, cause])
                self.assertEqual((balances(at_once), list(open_items(at_once).values())), (balances(entries), left))

    def test_found_and_missing_goods_are_explained(self):
        entries = self.book([
            START, event("b", "buy", 1, {"goods": [goods("ore", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
            event("m", "gap", 2, {"how": "missing", "goods": [goods("ore", 4)]}, {"place": "aurora"}),
            event("f", "gap", 3, {"how": "found", "goods": [goods("gas", 6)]}, {"place": "aurora"}),
            event("u", "use", 2, {"goods": [goods("ore", 3, of="m")], "into": [{"as": "upkeep"}]}, {"place": "aurora"}, known=9),
            event("g", "buy", 3, {"goods": [goods("gas", 6, 60, of="f")], "by": [CASH]}, {"place": "aurora", "party": "vega"}, known=9)])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 98940, "cr asset:stock aurora ore": 600, "cr asset:stock aurora gas": 60,
            "cr equity:unidentified aurora ore": 100, "cr expense:upkeep aurora ore": 300})
        self.expect(entries, {
            "item:ore in:bought aurora": -10, "item:ore held:free aurora": 6, "item:ore out:missing aurora": 1, "item:ore out:used aurora": 3,
            "item:gas held:free aurora": 6, "item:gas in:bought aurora vega": -6})
        self.expect(entries, {}, "unpriced:gas")
        self.assertEqual(open_items(entries), {"m:0": ("missing", 100)})

    def test_an_impaired_pool_keeps_its_writedown_in_step(self):
        entries = self.book([
            START, event("b", "buy", 1, {"goods": [goods("ore", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
            event("i", "impair", 2, {"goods": [goods("ore", 10, 200)]}, {"place": "aurora"}),
            event("m", "move", 3, {"goods": [goods("ore", 5)], "from": {"place": "aurora"}, "to": {"place": "borealis"}}),
            event("s", "sell", 4, {"goods": [goods("ore", 2, 100)], "by": [CASH]}, {"place": "borealis"})])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 99100, "cr asset:stock aurora ore": 500, "cr asset:writedown aurora ore": -100,
            "cr asset:stock borealis ore": 300, "cr asset:writedown borealis ore": -60, "cr expense:impairment aurora ore": 200,
            "cr expense:goods borealis ore": 160, "cr revenue:goods borealis ore": -100})

    def test_a_write_off_is_no_more_than_the_named_units_carry(self):
        aurora, less = {"place": "aurora"}, lambda name, units, amount: event(name, "impair", 5, {"cause": "price", "goods": [goods("plate", units, amount)]}, {"place": "aurora"})
        rows = [START, event("b", "buy", 1, {"goods": [goods("plate", 10, 8000)], "by": [CASH]}, aurora), event("r", "begin", 2, {"as": "reserve", "goods": [goods("plate", 3)], "from": aurora}, {"lot": "kept-1", **aurora})]
        left = lambda *told: {key[3:]: amount for key, amount in balances(self.book([*rows, *told]), {"cr"}).items() if "plate" in key}
        self.assertEqual(left(less("i", 6, 4800)), {"asset:stock aurora plate": 8000, "asset:writedown aurora plate": -4800, "expense:impairment:price aurora plate": 4800})
        self.assertEqual(left(less("i", 10, 1000), less("k", 6, 4200)), {"asset:stock aurora plate": 8000, "asset:writedown aurora plate": -5200, "expense:impairment:price aurora plate": 5200})
        self.refuse([*rows, less("i", 6, 4801)], "i: Only 4800 is left to impair")
        self.refuse([*rows, less("i", 10, 1000), less("k", 6, 4201)], "k: Only 4200 is left to impair")
        self.refuse([*rows, less("i", 11, 4800)], "i: Only 10 of plate are there to impair")

    def test_a_claim_says_why_it_is_worth_less(self):
        lent = event("l", "pay", 1, {"from": [CASH], "to": [{"as": "lent", "lot": "note-1", "amount": "4000"}]}, {"party": "vega"})
        less = event("i", "impair", 5, {"cause": "bankrupt", "claims": [{"as": "lent", "lot": "note-1", "amount": "60", "dueMs": "900", "purpose": "guest-water"}]}, {"party": "vega"})
        self.expect(self.book([START, lent, less]), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 96000, "cr asset:lent note-1 vega": 4000, "cr asset:allowance note-1 vega": -60, "cr expense:credit:bankrupt note-1 guest-water vega": 60,
            "clock memo:due note-1 vega": 900, "clock memo:contra note-1": -900})

    def test_one_pool_for_the_whole_entity(self):
        rows = [START, event("a", "buy", 1, {"goods": [goods("ore", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
                event("b", "buy", 2, {"goods": [goods("ore", 10, 3000)], "by": [CASH]}, {"place": "borealis"}),
                event("c", "gain", 3, {"how": "mined", "goods": [goods("ore", 20, None)]}, {"place": "quarry"}),
                event("m", "move", 4, {"goods": [goods("ore", 5)], "from": {"place": "aurora"}, "to": {"place": "borealis"}}),
                event("s", "sell", 5, {"goods": [goods("ore", 8, 100)], "by": [CASH]}, {"place": "borealis"})]
        entries = self.book(rows, pools="entity")
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 96100, "cr asset:stock ore": 3200,
                              "cr expense:goods borealis ore": 800, "cr revenue:goods borealis ore": -100})
        self.expect(entries, {"item:ore held:free aurora": 5, "item:ore held:free borealis": 7, "item:ore held:free quarry": 20,
                              "unpriced:ore held:free": 16, "unpriced:ore out:sold borealis": 4, "unpriced:ore in:mined quarry": -20,
                              "item:ore in:bought aurora": -10, "item:ore in:bought borealis": -10, "item:ore in:mined quarry": -20,
                              "item:ore out:sold borealis": 8})


class Things(Case):
    AURORA, BOREALIS = {"place": "aurora"}, {"place": "borealis"}
    SHIP = event("b", "buy", 1, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "9000", "residual": "1000", "life": {"in": "jumps", "units": "8"}}],
                                 "by": [CASH]}, {"place": "aurora"})
    OWNED = "cr asset:plant aurora hauler ship-1"
    WORN = "cr asset:wear aurora hauler ship-1"
    WAITS = "cr equity:unidentified aurora hauler ship-1"
    USED = "cr expense:wear aurora ship-1 haul"
    WORTH = {"cr memo:life:end ship-1": 1000, "cr memo:contra ship-1": -1000}

    def seen(self, name, time, units, at=None, **rest):
        return event(name, "count", time, {"goods": [goods("hauler", units, lot="ship-1")]}, at, **rest)

    def flown(self, name, time, jumps):
        return event(name, "wear", time, {"units": str(jumps), "into": [{"as": "wear"}]}, {"lot": "ship-1", "purpose": "haul"})

    def fleet(self, *rows):
        return self.book([START, self.SHIP, self.flown("w1", 2, 2), *rows])

    def money(self, entries):
        return {key: value for key, value in balances(entries, {"cr"}).items() if key not in ("cr equity:opening", self.USED)}

    def units(self, entries, unit="item:hauler"):
        return {key.split(" ", 1)[1]: value for key, value in balances(entries, {unit}).items() if "memo:" not in key and ":bought" not in key}

    def test_a_missing_ship_waits_and_comes_back_as_it_was(self):
        gone = self.seen("gone", 5, 0)
        waiting = self.fleet(gone)
        self.expect(waiting, {"cr equity:opening": -100000, "cr asset:cash treasury": 91000, self.USED: 2000, self.WAITS: 7000})
        self.expect(waiting, {"item:hauler in:bought aurora ship-1": -1, "item:hauler out:missing aurora ship-1": 1,
                              "count memo:counted aurora hauler ship-1": 1, "count memo:contra ship-1": -1}, "item:hauler", "count", "life:jumps")
        self.assertEqual(list(open_items(waiting).values()), [("missing", 7000)])
        back = self.fleet(gone, self.seen("here", 9, 1), self.flown("w2", 10, 3))
        self.expect(back, {"cr equity:opening": -100000, "cr asset:cash treasury": 91000, self.USED: 5000, self.OWNED: 9000, self.WORN: -5000, **self.WORTH})
        self.expect(back, {"item:hauler in:bought aurora ship-1": -1, "item:hauler held:service aurora ship-1": 1, "item:hauler memo:counted aurora hauler ship-1": 1,
                           "item:hauler memo:contra ship-1": -1, "life:jumps memo:life ship-1": 3, "life:jumps memo:contra ship-1": -3}, "item:hauler", "life:jumps")
        self.assertEqual(open_items(back), {})

    def test_what_a_count_of_one_ship_says(self):
        gone, sold = self.seen("gone", 5, 0), event("s", "sell", 3, {"plant": [{"lot": "ship-1", "amount": "9500"}], "by": [CASH]}, {**self.AURORA, "party": "vega"})
        lost = event("s", "lose", 3, {"cause": "raid", "plant": [{"lot": "ship-1"}]})
        aurora, borealis, cash = "aurora ship-1", "borealis ship-1", {"cr asset:cash treasury": 91000}
        here, held = {**cash, self.OWNED: 9000, self.WORN: -2000, **self.WORTH}, {f"held:service {aurora}": 1}
        there, moved = {**cash, "cr asset:plant borealis hauler ship-1": 9000, "cr asset:wear borealis hauler ship-1": -2000, **self.WORTH}, {f"held:service {borealis}": 1}
        paid, handed = {"cr asset:cash treasury": 100500, "cr revenue:gain aurora hauler ship-1 vega": -2500}, {f"out:sold {aurora} vega": 1}
        raided, wrecked = {**cash, "cr expense:loss:raid aurora hauler ship-1": 7000}, {f"out:lost {aurora}": 1}
        waiting, missing, line = {**cash, self.WAITS: 7000}, {f"out:missing {aurora}": 1}, [("missing", 7000)]
        for name, before, count, money, units, blank, waits in (
                ("where the books have it", [], (1, self.AURORA), here, held, 0, []),
                ("somewhere", [], (1, None), here, held, 0, []),
                ("at another place", [], (1, self.BOREALIS), there, moved, 0, []),
                ("missing, and now at another place", [gone], (1, self.BOREALIS), there, moved, 0, []),
                ("sold, and still there", [sold], (1, self.AURORA), paid, {**handed, f"in:found {aurora}": -1, **held}, 1, []),
                ("lost, and still there", [lost], (1, self.BOREALIS), raided, {**wrecked, f"in:found {borealis}": -1, **moved}, 1, []),
                ("lost, and still somewhere", [lost], (1, None), raided, {**wrecked, f"in:found {aurora}": -1, **held}, 1, []),
                ("not where it is not", [], (0, self.BOREALIS), here, held, 0, []),
                ("not here", [], (0, self.AURORA), waiting, missing, 0, line),
                ("missing twice", [gone], (0, None), waiting, missing, 0, line),
                ("sold, and not there", [sold], (0, self.AURORA), paid, handed, 0, []),
                ("lost, and not there", [lost], (0, None), raided, wrecked, 0, []),
                ("nobody could look", [], (None, None), here, held, 0, [])):
            with self.subTest(count=name):
                entries = self.fleet(*before, self.seen("n", 9, *count))
                self.assertEqual(self.money(entries), money)
                self.assertEqual(self.units(entries), units)
                self.assertEqual(sum(value for key, value in self.units(entries, "unpriced:hauler").items() if key.startswith("held:")), blank)
                self.assertEqual(list(open_items(entries).values()), waits)

    def test_goods_seen_in_a_ship_say_where_the_ship_is(self):
        load = [event("k", "buy", 1, {"goods": [goods("kit", 4, 400)], "by": [CASH]}, self.AURORA), event("m", "move", 3, {"goods": [goods("kit", 4)], "from": self.AURORA, "to": {"lot": "ship-1"}})]
        look = lambda units, at: event("n", "count", 9, {"goods": [goods("kit", units, lot="ship-1")]}, at)
        cash, here = {"cr asset:cash treasury": 90600, **self.WORTH}, {self.OWNED: 9000, self.WORN: -2000, "cr asset:plant aurora kit ship-1": 400}
        there = {"cr asset:plant borealis hauler ship-1": 9000, "cr asset:wear borealis hauler ship-1": -2000, "cr asset:plant borealis kit ship-1": 300, "cr equity:unidentified borealis kit ship-1": 100}
        for units, at, wanted in ((3, self.BOREALIS, there), (0, self.BOREALIS, here), (None, self.BOREALIS, here), (4, self.AURORA, here), (4, None, here)):
            with self.subTest(units=units, at=at):
                self.assertEqual(self.money(self.fleet(*load, look(units, at))), {**cash, **wanted})
        gone = self.fleet(*load, self.seen("gone", 5, 0), look(3, self.BOREALIS))
        self.assertEqual((self.money(gone), list(open_items(gone).values())), ({**cash, **there}, [("missing", 100)]))

    def test_a_ship_at_an_unknown_place_is_placed_by_the_count_that_sees_it(self):
        ship = event("b", "buy", 1, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "9000"}], "by": [CASH]})
        for units, at, wanted in ((1, self.AURORA, {self.OWNED: 9000}), (0, self.AURORA, {"cr asset:plant hauler ship-1": 9000}),
                                  (1, None, {"cr asset:plant hauler ship-1": 9000}), (0, None, {"cr equity:unidentified hauler ship-1": 9000})):
            with self.subTest(units=units, at=at):
                self.expect(self.book([START, ship, self.seen("n", 5, units, at)]), {"cr equity:opening": -100000, "cr asset:cash treasury": 91000, **wanted})

    def test_a_ship_that_the_books_do_not_know_is_found_until_its_receipt_arrives(self):
        seen, late = self.seen("n", 5, 1, self.AURORA), {**self.SHIP, "admittedMs": "8"}
        self.assertEqual(self.units(self.book([START, seen])), {"in:found aurora ship-1": -1, "held:free aurora ship-1": 1})
        entries = self.book([START, seen, late])
        self.assertEqual([entry["id"] for entry in entries], ["start", "n", "b", "n/r2"])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 91000, self.OWNED: 9000, **self.WORTH})
        self.assertEqual(self.units(entries), {"held:service aurora ship-1": 1})
        self.refuse([START, self.seen("n", 5, 1)], "n: ship-1 has not begun")

    def test_a_later_event_that_uses_a_missing_ship_shows_that_it_was_there(self):
        gone, party = self.seen("gone", 5, 0), {**self.AURORA, "party": "vega"}
        cash, there = {"cr asset:cash treasury": 91000}, {"cr asset:plant borealis hauler ship-1": 9000, "cr asset:wear borealis hauler ship-1": -2000, **self.WORTH}
        here = {self.OWNED: 9000, self.WORN: -2000, **self.WORTH}
        for name, row, wanted in (
                ("sold", event("x", "sell", 9, {"plant": [{"lot": "ship-1", "amount": "9500"}], "by": [CASH]}, party), {"cr asset:cash treasury": 100500, "cr revenue:gain aurora hauler ship-1 vega": -2500}),
                ("swapped", event("x", "buy", 9, {"goods": [goods("plate", 4)], "give": [{"lot": "ship-1"}]}, party), {**cash, "cr asset:stock aurora plate": 7000}),
                ("lost", event("x", "lose", 9, {"cause": "raid", "plant": [{"lot": "ship-1"}]}), {**cash, "cr expense:loss:raid aurora hauler ship-1": 7000}),
                ("given up", event("x", "lose", 9, {"cause": "shrinkage", "plant": [{"lot": "ship-1"}]}), {**cash, "cr expense:shrinkage aurora hauler ship-1": 7000}),
                ("scrapped", event("x", "close", 9, {"into": [{"as": "disposal"}]}, {"lot": "ship-1"}), {**cash, "cr expense:impairment:disposal aurora hauler ship-1": 7000}),
                ("moved", event("x", "move", 9, {"plant": [{"lot": "ship-1"}], "to": self.BOREALIS}), {**cash, **there}),
                ("repaired", event("x", "spend", 9, {"by": [{**CASH, "amount": "500"}], "into": [{"to": "ship-1"}]}), {"cr asset:cash treasury": 90500, self.OWNED: 9500, self.WORN: -2000, **self.WORTH}),
                ("on a trip", event("x", "begin", 9, {"as": "run", "with": "ship-1"}, {"lot": "trip-1", **self.AURORA}), {**cash, **here}),
                ("found", event("x", "gap", 9, {"how": "found", "goods": [goods("hauler", 1, lot="ship-1")]}), {**cash, **here}),
                ("found elsewhere", event("x", "gap", 9, {"how": "found", "goods": [goods("hauler", 1, lot="ship-1")]}, self.BOREALIS), {**cash, **there})):
            with self.subTest(use=name):
                entries = self.fleet(gone, row)
                self.assertEqual(self.money(entries), wanted)
                self.assertEqual(open_items(entries), {})
                self.assertNotIn("out:missing aurora ship-1", self.units(entries))
        flown = self.fleet(gone, self.flown("w2", 9, 3))
        self.expect(flown, {"cr equity:opening": -100000, **cash, self.USED: 5000, self.OWNED: 9000, self.WORN: -5000, **self.WORTH})
        self.assertEqual(open_items(flown), {})

    def test_a_late_notice_closes_the_line_of_a_missing_ship(self):
        gone, party = self.seen("gone", 5, 0), {**self.AURORA, "party": "vega"}
        lost = lambda time: event("x", "lose", time, {"cause": "raid", "plant": [{"lot": "ship-1"}]}, known=8)
        sold = event("x", "sell", 4, {"plant": [{"lot": "ship-1", "amount": "9500"}], "by": [CASH]}, party, known=8)
        raided = {"cr asset:cash treasury": 91000, "cr expense:loss:raid aurora hauler ship-1": 7000}
        for name, notice, wanted in (("lost before the count", lost(4), raided), ("lost at some time before the count", lost(5), raided),
                                     ("sold before the count", sold, {"cr asset:cash treasury": 100500, "cr revenue:gain aurora hauler ship-1 vega": -2500})):
            with self.subTest(notice=name):
                entries = self.fleet(gone, notice)
                self.assertEqual([entry["id"] for entry in entries[-2:]], ["x", "gone/r2"])
                self.assertEqual(self.money(entries), wanted)
                self.assertEqual(open_items(entries), {})
                self.assertNotIn("out:missing aurora ship-1", self.units(entries))

    def test_a_ship_whose_cost_was_explained_as_money_is_found_without_one(self):
        paid = event("x", "spend", 5, {"by": [{"as": "gap", "of": "gone", **self.AURORA, "item": "hauler", "lot": "ship-1", "amount": "7000"}],
                                       "into": [{"as": "loss:raid", **self.AURORA, "item": "hauler", "lot": "ship-1"}]}, known=8)
        entries = self.fleet(self.seen("gone", 5, 0), paid)
        self.assertEqual(open_items(entries), {})
        entries = self.fleet(self.seen("gone", 5, 0), paid, self.seen("here", 9, 1))
        self.assertEqual(self.money(entries), {"cr asset:cash treasury": 91000, "cr expense:loss:raid aurora hauler ship-1": 7000})
        self.assertEqual(self.units(entries), {"out:missing aurora ship-1": 1, "in:found aurora ship-1": -1, "held:service aurora ship-1": 1})
        self.assertEqual(self.units(entries, "unpriced:hauler"), {"in:found aurora ship-1": -1, "held:service aurora ship-1": 1})

    def test_the_modules_of_a_ship_are_missing_with_it(self):
        fitted = [START, event("b", "buy", 1, {"goods": [goods("laser", 2, 1000)], "plant": [{"lot": "ship-1", "item": "hauler", "amount": "9000"}], "by": [CASH]}, self.AURORA),
                  event("f", "move", 2, {"goods": [goods("laser", 2)], "from": self.AURORA, "to": {"lot": "ship-1"}})]
        both = lambda name, time, ship, lasers, at=None: event(name, "count", time, {"goods": [goods("laser", lasers, lot="ship-1"), goods("hauler", ship, lot="ship-1")]}, at)
        gone, cash, waits = both("gone", 5, 0, 0), {"cr asset:cash treasury": 90000}, "cr equity:unidentified aurora laser ship-1"
        self.assertEqual(self.money(self.book([*fitted, gone])), {**cash, self.WAITS: 9000, waits: 1000})
        self.assertEqual(sorted(open_items(self.book([*fitted, gone])).values()), [("missing", 1000), ("missing", 9000)])
        whole = {**cash, self.OWNED: 9000, "cr asset:plant aurora laser ship-1": 1000}
        for name, row, wanted, waiting in (
                ("back", self.seen("here", 9, 1), whole, []), ("both are back", both("here", 9, 1, 2), whole, []),
                ("a module shows the ship", event("here", "count", 9, {"goods": [goods("laser", 2, lot="ship-1")]}), whole, []),
                ("elsewhere, and one module less", both("here", 9, 1, 1, self.BOREALIS), {
                    **cash, "cr asset:plant borealis hauler ship-1": 9000, "cr asset:plant borealis laser ship-1": 500, "cr equity:unidentified borealis laser ship-1": 500}, [("missing", 500)])):
            with self.subTest(count=name):
                entries = self.book([*fitted, gone, row])
                self.assertEqual(self.money(entries), wanted)
                self.assertEqual(list(open_items(entries).values()), waiting)
        spare = event("s", "buy", 3, {"goods": [goods("laser", 2, 600)], "by": [CASH]}, self.AURORA)
        fits = event("t", "move", 9, {"goods": [goods("laser", 2)], "from": self.AURORA, "to": {"lot": "ship-1"}})
        self.assertEqual(self.money(self.book([*fitted, spare, gone, fits])), {"cr asset:cash treasury": 89400, self.OWNED: 9000, "cr asset:plant aurora laser ship-1": 1600})
        off = {**cash, self.OWNED: 9000, "cr asset:plant aurora laser ship-1": 500, "cr asset:stock aurora laser": 500}
        self.assertEqual(self.money(self.book([*fitted, gone, event("t", "move", 9, {"goods": [goods("laser", 1)], "from": {"lot": "ship-1"}, "to": self.AURORA})])), off)
        taken = event("t", "move", 5, {"goods": [goods("laser", 1, lot="ship-1", of="gone")], "to": self.AURORA}, known=8)
        self.assertEqual(self.money(self.book([*fitted, gone, taken])), {**cash, self.WAITS: 9000, waits: 500, "cr asset:stock aurora laser": 500})
        entries = self.book([*fitted, gone, taken, self.seen("here", 9, 1)])
        self.assertEqual(self.money(entries), off)
        self.assertEqual(self.units(entries, "item:laser"), {"held:free aurora": 1, "held:service aurora ship-1": 1})

    def test_a_ship_that_cost_nothing_comes_back_too(self):
        gift = event("b", "gain", 1, {"how": "looted", "plant": [{"lot": "ship-1", "item": "hauler", "amount": None}]}, self.AURORA)
        entries = self.book([START, gift, self.seen("gone", 5, 0), self.seen("here", 9, 1)])
        self.assertEqual((self.money(entries), self.units(entries)), ({"cr asset:cash treasury": 100000}, {"in:looted aurora ship-1": -1, "held:service aurora ship-1": 1}))

    def test_a_ship_is_found_before_it_is_sold_and_used_before_it_is_missed(self):
        found = lambda name: event(name, "gap", 9, {"how": "found", "goods": [goods("hauler", 1, lot="ship-1")]})
        missed = lambda name: event(name, "gap", 9, {"how": "missing", "goods": [goods("hauler", 1, lot="ship-1")]})
        sold = lambda name: event(name, "sell", 9, {"plant": [{"lot": "ship-1", "amount": "9500"}], "by": [CASH]}, {**self.AURORA, "party": "vega"})
        flown = lambda name: self.flown(name, 9, 3)
        for one, other in (("x", "y"), ("y", "x")):
            with self.subTest(first=one):
                entries = self.fleet(self.seen("gone", 5, 0), found(one), sold(other))
                self.assertEqual(self.money(entries), {"cr asset:cash treasury": 100500, "cr revenue:gain aurora hauler ship-1 vega": -2500})
                self.assertEqual(self.units(entries), {"out:sold aurora ship-1 vega": 1})
                entries = self.fleet(self.seen("gone", 5, 0), found(one), flown(other))
                self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 91000, self.USED: 5000, self.OWNED: 9000, self.WORN: -5000, **self.WORTH})
                entries = self.fleet(missed(one), flown(other))
                self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 91000, self.USED: 5000, self.WAITS: 4000})

    def test_a_missing_ship_keeps_its_trip_and_its_pledge(self):
        gone, here = self.seen("gone", 5, 0), self.seen("here", 9, 1)
        trip = event("t", "begin", 3, {"as": "run", "with": "ship-1"}, {**self.AURORA, "lot": "trip-1", "purpose": "haul"})
        over = lambda time: event("u", "close", time, {}, {"lot": "trip-1"})
        loan = event("l", "collect", 3, {"from": [{"as": "borrowed"}], "to": [{**CASH, "amount": "500"}]}, {"lot": "loan-1", "party": "bank"})
        bond = lambda name, time, *things: event(name, "amend", time, {"pledged": list(things)}, {"lot": "loan-1"})
        paid = event("q", "pay", 7, {"from": [CASH], "to": [{"as": "borrowed", "amount": "500"}]}, {"lot": "loan-1", "party": "bank"})
        given_up = event("x", "lose", 9, {"cause": "shrinkage", "plant": [{"lot": "ship-1"}]})
        marks = lambda *rows: sum(value for key, value in balances(self.fleet(*rows), {"count"}).items() if "memo:open:busy" in key or ":pledge:" in key)
        for name, wanted, *rows in (
                ("on its trip", 1, trip, gone), ("back on its trip", 1, trip, gone, here), ("back when the trip is over", 0, trip, gone, over(6), here),
                ("given up on its trip", 0, trip, gone, given_up), ("given up, and then the trip ends", 0, trip, gone, given_up, over(10)),
                ("pledged", 1, loan, bond("p", 4, "ship-1"), gone), ("pledged and back", 1, loan, bond("p", 4, "ship-1"), gone, here),
                ("pledged again while it is missing", 1, loan, bond("p", 4, "ship-1"), gone, bond("p2", 6, "ship-1")), ("free while it is missing", 0, loan, bond("p", 4, "ship-1"), gone, bond("p2", 6)),
                ("paid while it is missing", 0, loan, bond("p", 4, "ship-1"), gone, paid, here), ("pledged and given up", 0, loan, bond("p", 4, "ship-1"), gone, given_up)):
            with self.subTest(ship=name):
                self.assertEqual(marks(*rows), wanted)

    def test_rights_are_counted_by_their_number(self):
        berth = event("i", "begin", 1, {"as": "right", "cash": [{"place": "treasury", "amount": "400"}], "life": {"in": "days", "units": "8"}}, {**self.AURORA, "lot": "berth-1", "party": "empire"})
        worn = lambda name, time, days: event(name, "wear", time, {"units": str(days), "into": [{"as": "upkeep"}]}, {"lot": "berth-1"})
        look = lambda name, time, units, at=None: event(name, "count", time, {"goods": [goods("berth", units, lot="berth-1")]}, at)
        rows = [START, berth, worn("w1", 2, 2)]
        used, held, waits = "cr expense:upkeep aurora berth-1 empire", "cr asset:right berth-1 empire", "cr equity:unidentified aurora berth-1"
        whole = {"cr equity:opening": -100000, "cr asset:cash treasury": 99600, used: 100}
        for name, counts, wanted, waiting in (
                ("there", [look("n", 5, 1)], {held: 300}, []), ("not at another place", [look("n", 5, 0, self.BOREALIS)], {held: 300}, []),
                ("gone", [look("n", 5, 0)], {waits: 300}, [("missing", 300)]), ("gone twice", [look("n", 5, 0), look("m", 6, 0)], {waits: 300}, [("missing", 300)]),
                ("there, and then gone", [look("n", 4, 1), look("m", 5, 0)], {waits: 300}, [("missing", 300)]),
                ("back", [look("n", 5, 0), look("m", 9, 1)], {held: 300}, []),
                ("nobody could look, then gone, then back", [look("k", 4, None), look("n", 5, 0), look("m", 9, 1)], {held: 300}, [])):
            with self.subTest(right=name):
                entries = self.book([*rows, *counts])
                self.expect(entries, {**whole, **wanted})
                self.assertEqual(list(open_items(entries).values()), waiting)
                told = sum(count["data"]["goods"][0]["units"] is not None for count in counts)
                self.assertEqual({key.split(" ")[1]: value for key, value in balances(entries, {"count"}).items() if "contra" not in key}, {"memo:counted": told})
                self.expect(entries, {}, "item:berth")
        used_again = self.book([*rows, look("k", 4, None), look("n", 5, 0), worn("w2", 9, 3)])
        self.expect(used_again, {"count memo:counted aurora berth berth-1": 1, "count memo:contra berth-1": -1})
        self.expect(self.book([*rows, look("n", 5, 0), worn("w2", 9, 3)]), {**whole, used: 250, held: 150})
        loan = [event("l", "collect", 3, {"from": [{"as": "borrowed"}], "to": [{**CASH, "amount": "50"}]}, {"lot": "loan-1", "party": "bank"}),
                event("p", "amend", 4, {"pledged": ["berth-1"]}, {"lot": "loan-1"})]
        self.assertEqual(balances(self.book([*rows, *loan, look("n", 5, 0)]), {"count"})["count memo:exposed:pledge:loan-1 berth-1 bank"], 1)
        policy = event("i", "begin", 1, {"as": "prepaid", "cash": [{"place": "treasury", "amount": "400"}]}, {**self.AURORA, "lot": "berth-1", "party": "empire"})
        self.expect(self.book([START, policy, look("n", 5, 0)]), {"cr equity:opening": -100000, "cr asset:cash treasury": 99600, "cr equity:unidentified aurora berth-1": 400})
        self.expect(self.book([START, policy, look("n", 5, 0), look("m", 9, 1)]), {"cr equity:opening": -100000, "cr asset:cash treasury": 99600, "cr asset:advance berth-1 empire": 400})
        anywhere = event("i", "begin", 1, {"as": "right", "cash": [{"place": "treasury", "amount": "400"}]}, {"lot": "berth-1", "party": "empire"})
        self.expect(self.book([START, anywhere, look("n", 5, 1, self.AURORA)]), {"cr equity:opening": -100000, "cr asset:cash treasury": 99600, held: 400})
        self.expect(self.book([START, anywhere, look("n", 5, 0, self.AURORA)]), {"cr equity:opening": -100000, "cr asset:cash treasury": 99600, "cr equity:unidentified berth-1": 400})

    def test_a_right_that_costs_nothing_any_more_is_still_there_when_it_is_seen(self):
        right = lambda **more: event("i", "begin", 1, {"as": "right", "life": {"in": "days", "units": "8"}, **more}, {**self.AURORA, "lot": "berth-1", "party": "empire"})
        worn = lambda name, time, days, evidence=True: event(name, "wear", time, {"units": str(days), "into": [{"as": "upkeep"}]}, {"lot": "berth-1"}, evidence=evidence)
        look = lambda name, time, units: event(name, "count", time, {"goods": [goods("berth", units, lot="berth-1")]}, self.AURORA)
        longer = event("m", "amend", 9, {"life": {"in": "days", "units": "12"}}, {"lot": "berth-1"})
        shut = lambda name, time: event(name, "close", time, {"into": [{"as": "other"}]}, {"lot": "berth-1"})
        paid, free = [START, right(cash=[{"place": "treasury", "amount": "400"}]), worn("w", 3, 8)], [START, right()]
        money = {"cr equity:opening": -100000, "cr asset:cash treasury": 99600, "cr expense:upkeep aurora berth-1 empire": 400}
        for name, rows, cost, days in (
                ("used up and gone", [*paid, look("n", 5, 0)], money, 0), ("used up, gone and seen", [*paid, look("n", 5, 0), look("m", 9, 1)], money, 0),
                ("used up, gone and longer", [*paid, look("n", 5, 0), longer], money, 12), ("used up, gone, longer and used", [*paid, look("n", 5, 0), longer, worn("x", 10, 5)], money, 7),
                ("used up, gone and over", [*paid, look("n", 5, 0), shut("m", 9)], money, 0),
                ("free and gone", [*free, look("n", 5, 0)], None, 0), ("free, gone and seen", [*free, look("n", 5, 0), look("m", 9, 1)], None, 8),
                ("free, gone and used", [*free, look("n", 5, 0), worn("x", 9, 3)], None, 5), ("free, gone and over", [*free, look("n", 5, 0), shut("m", 9)], None, 0)):
            with self.subTest(right=name):
                entries = self.book(rows)
                self.expect(entries, cost or {"cr equity:opening": -100000, "cr asset:cash treasury": 100000})
                self.expect(entries, {"life:days memo:life berth-1": days, "life:days memo:contra berth-1": -days} if days else {}, "life:days")
                self.assertEqual(open_items(entries), {})
        for name, rows in (("used up", paid), ("free", free)):
            with self.subTest(over=name):
                self.refuse([*rows, look("n", 5, 0), shut("m", 9), shut("x", 10)], "x: berth-1 is closed")
                self.refuse([*rows, look("n", 5, 0), worn("x", 9, 1, evidence=False)], "x: berth-1 is missing since n. Only a record brings it back. Name a receipt in evidence")

    def test_what_changes_nothing_has_no_entry(self):
        right = event("i", "begin", 1, {"as": "right", "cash": [{"place": "treasury", "amount": "6000"}], "life": {"in": "days", "units": "30"}}, {**self.AURORA, "lot": "berth-1", "party": "empire"})
        worn = lambda name, time, days: event(name, "wear", time, {"units": str(days), "into": [{"as": "upkeep"}]}, {"lot": "berth-1"})
        entries = self.book([START, right, worn("w", 20, 10), worn("x", 41, 21), worn("y", 42, 1)])
        self.assertEqual([entry["id"] for entry in entries], ["start", "i", "w", "x"])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 94000, "cr expense:upkeep aurora berth-1 empire": 6000})
        self.assertEqual([sum(int(move["amount"]) for move in entry["moves"] if move["unit"] == "cr") for entry in entries[2:]], [2000, 4000])

    def test_nothing_is_left_in_what_has_ended(self):
        trip = [START, event("b", "buy", 1, {"goods": [goods("ore", 5, 50)], "by": [CASH]}, self.AURORA),
                event("t", "begin", 2, {"as": "run", "goods": [goods("ore", 5)], "from": self.AURORA}, {**self.AURORA, "lot": "trip-1"}),
                event("u", "close", 3, {"to": self.AURORA}, {"lot": "trip-1"})]
        bid = [START, event("t", "begin", 2, {"as": "bid", "cash": [{"place": "treasury", "amount": "400"}]}, {**self.AURORA, "lot": "bid-1"}),
               event("u", "close", 3, {"cash": [{"place": "treasury"}]}, {"lot": "bid-1"})]
        for name, rows, count in (("goods", trip, {"goods": [goods("ore", 0, lot="trip-1")]}), ("escrow", bid, {"cash": [{"lot": "bid-1", "amount": "0"}]}),
                                  ("goods nobody could count", trip, {"goods": [goods("ore", None, lot="trip-1")]})):
            with self.subTest(what=name):
                before, after = self.book(rows), self.book([*rows, event("n", "count", 5, count)])
                self.assertEqual(balances(before, {"cr", "item:ore"}), balances(after, {"cr", "item:ore"}))
                self.assertEqual([move["to"]["account"] for move in after[-1]["moves"]], ["memo:unknown" if name.endswith("count") else "memo:counted"])


class Works(Case):
    FOUNDRY, JOB, SITE = {"place": "foundry"}, {"lot": "job-1"}, {"lot": "slip-1"}
    BUY = event("b", "buy", 1, {"goods": [goods("ore", 10, 1000)], "by": [CASH]}, {"place": "foundry"})
    USE = event("u", "use", 3, {"goods": [goods("ore", 4)], "from": {"lot": "job-1"}}, {"lot": "job-1"})
    PAY = event("f", "spend", 3, {"by": [{**CASH, "amount": "70"}], "into": [{"to": "job-1", "as": "labor"}]})
    WAITS, INSIDE, LOST = "item:ore held:reserved foundry job-1", "item:ore held:job foundry job-1", "item:ore out:missing foundry job-1"
    HERE = {"cr asset:stock foundry ore": 600, "cr asset:wip foundry job-1": 400, "cr asset:wip:labor foundry job-1": 70}
    GONE = {"cr equity:unidentified foundry ore job-1": 600, "cr equity:unidentified foundry plate job-1": 400 + 70}

    def begin(self, *makes, cash=()):
        return event("j", "begin", 2, {"as": "job", "goods": [goods("ore", 10)], "from": self.FOUNDRY, "makes": [*makes] or [goods("plate", 5)],
                                       **({"cash": list(cash)} if cash else {})}, {**self.JOB, **self.FOUNDRY})

    def runs(self, *rows, first=None):
        return self.book([START, self.BUY, first or self.begin(), self.USE, self.PAY, *rows])

    def seen(self, name, time, *rows, lot="job-1", **more):
        return event(name, "count", time, {"goods": [goods(item, units, lot=lot) for item, units in rows]}, **more)

    def gap(self, name, time, how, *rows, lot="job-1", **more):
        return event(name, "gap", time, {"how": how, "goods": [goods(item, units, lot=lot) for item, units in rows]}, **more)

    def money(self, entries):
        return {key: value for key, value in balances(entries, {"cr"}).items() if not key.startswith(("cr equity:opening", "cr asset:cash", "cr memo:"))}

    def units(self, entries, item="ore"):
        return {key: value for key, value in balances(entries, {f"item:{item}"}).items() if "memo:" not in key and "in:bought" not in key}

    def marks(self, entries, word):
        return {key.replace(f"memo:{word}", "").replace("  ", " "): value for key, value in balances(entries).items() if f" memo:{word}" in key}

    def test_a_count_of_a_job_says_what_is_still_to_come(self):
        once = lambda *items: {f"count foundry {item} job-1": 1 for item in items}
        for name, rows, plates, seen in (
                ("as many as the books expect", [("plate", 5)], 5, once("plate")),
                ("fewer", [("plate", 3)], 3, once("plate")),
                ("more", [("plate", 7)], 7, once("plate")),
                ("all that went into it", [("ore", 10)], 5, {**once("ore"), "item:ore foundry ore job-1": 10}),
                ("both", [("ore", 10), ("plate", 4)], 4, {**once("ore", "plate"), "item:ore foundry ore job-1": 10})):
            with self.subTest(count=name):
                entries = self.runs(self.seen("n", 9, *rows))
                self.assertEqual((self.money(entries), self.units(entries), open_items(entries)), (self.HERE, {self.WAITS: 6, self.INSIDE: 4}, {}))
                self.assertEqual(self.marks(entries, "open"), {"count :job foundry job-1": 1, "item:plate :product foundry job-1": plates})
                self.assertEqual(self.marks(entries, "counted"), seen)
        plan = event("a", "amend", 4, {"makes": [goods("gear", 2)]}, self.JOB)
        self.assertEqual(self.marks(self.runs(plan, self.seen("n", 9, ("plate", 3))), "open"), {"count :job foundry job-1": 1, "item:gear :product foundry job-1": 2, "item:plate :product foundry job-1": 3})
        blind = self.runs(self.seen("n", 9, ("plate", None)))
        self.assertEqual((self.marks(blind, "unknown"), self.marks(blind, "open")["item:plate :product foundry job-1"]), (once("plate"), 5))

    def test_a_job_that_is_gone_leaves_all_it_held_and_cost_on_open_lines(self):
        by_ore = {"cr equity:unidentified foundry ore job-1": 600 + 400 + 70}
        for name, row, money, marks in (
                ("nothing is still to come", self.seen("n", 9, ("plate", 0)), self.GONE, 1),
                ("nothing goes in and nothing comes out", self.seen("n", 9, ("ore", 0), ("plate", 0)), self.GONE, 2),
                ("somebody misses it", self.gap("n", 9, "missing", ("plate", 5)), self.GONE, 0),
                ("somebody misses all of it", self.gap("n", 9, "missing", ("plate", 5), ("ore", 10)), self.GONE, 0),
                ("somebody misses the ore", self.gap("n", 9, "missing", ("ore", 10), ("plate", 5)), by_ore, 0)):
            with self.subTest(event=name):
                entries = self.runs(row)
                self.assertEqual((self.money(entries), self.units(entries)), (money, {self.LOST: 10}))
                self.assertEqual((self.marks(entries, "open"), sum(self.marks(entries, "counted").values())), ({}, marks))
                self.assertEqual(sorted(open_items(entries).values()), [("missing", 70), ("missing", 400), ("missing", 600)])
                self.assertEqual({move["basis"] for move in entries[-1]["moves"] if "memo:" not in move["from"]["account"]}, {"unexplained"})
        self.expect(self.runs(self.seen("n", 9, ("plate", 0)), self.seen("m", 12, ("plate", 0))), self.GONE | {"cr equity:opening": -100000, "cr asset:cash treasury": 100000 - 1000 - 70})

    def test_a_missing_job_comes_back_as_it_was(self):
        gone, held = self.seen("n", 9, ("plate", 0)), {self.WAITS: 6, self.INSIDE: 4}
        more = {**self.HERE, "cr asset:wip:labor foundry job-1": 70 + 30}
        made, spent = {"cr asset:stock foundry plate": 600 + 400 + 70}, {"item:ore out:spent foundry job-1": 10}
        ends = lambda time, **rest: event("m", "yield", time, {"used": [goods("ore", 6)], "goods": [goods("plate", 5)], "final": True}, self.JOB, **rest)
        waste = {"cr asset:stock foundry ore": 600, "cr expense:waste foundry job-1": 470}
        for name, row, money, units, plates in (
                ("it is on the list again", self.seen("m", 12, ("plate", 4)), self.HERE, held, 4),
                ("its ore is seen", self.seen("m", 12, ("ore", 10)), self.HERE, held, 5),
                ("somebody finds it", self.gap("m", 12, "found", ("plate", 5)), self.HERE, held, 5),
                ("somebody finds all of it", self.gap("m", 12, "found", ("ore", 10), ("plate", 5)), self.HERE, held, 5),
                ("somebody finds it and more", self.gap("m", 12, "found", ("plate", 5), ("steel", 2)), self.HERE, held, 5),
                ("more is paid into it", event("m", "spend", 12, {"by": [{**CASH, "amount": "30"}], "into": [{"to": "job-1", "as": "labor"}]}), more, held, 5),
                ("it ends", ends(12), made, spent, None),
                ("it had ended before", ends(6, known=20), made, spent, None),
                ("it is cancelled", event("m", "close", 12, {"to": self.FOUNDRY, "into": [{"as": "waste"}]}, self.JOB), waste, {"item:ore held:free foundry": 6, "item:ore out:lost foundry job-1": 4}, None)):
            with self.subTest(event=name):
                entries = self.runs(gone, row)
                self.assertEqual((self.money(entries), self.units(entries), open_items(entries)), (money, units, {}))
                self.assertEqual(self.marks(entries, "open"), {} if plates is None else {"count :job foundry job-1": 1, "item:plate :product foundry job-1": plates})
                if int(row["effectiveMs"]) > 9:
                    self.refuse([START, self.BUY, self.begin(), self.USE, self.PAY, gone, {**row, "evidence": []}], "m: job-1 is missing since n. Only a record brings it back")
        self.assertEqual(self.units(self.runs(gone, self.gap("m", 12, "found", ("plate", 5), ("steel", 2))), "steel"), {"item:steel in:found foundry job-1": -2, "item:steel held:reserved foundry job-1": 2})
        steel = event("s", "buy", 1, {"goods": [goods("steel", 3, 90)], "by": [CASH]}, self.FOUNDRY)
        both = event("n", "gap", 9, {"how": "missing", "goods": [goods("steel", 2, place="foundry"), goods("plate", 5, lot="job-1")]})
        entries = self.runs(steel, both, self.seen("m", 12, ("plate", 4)))
        self.assertEqual(self.money(entries), {**self.HERE, "cr asset:stock foundry steel": 30, "cr equity:unidentified foundry steel": 60})
        self.assertEqual(self.units(entries, "steel"), {"item:steel held:free foundry": 1, "item:steel out:missing foundry": 2})

    def test_money_set_aside_for_a_job_goes_and_comes_with_it(self):
        first, purse = self.begin(cash=[{"place": "treasury", "amount": "900"}]), "cr asset:restricted foundry job-1"
        gone = self.runs(self.seen("n", 9, ("plate", 0)), first=first)
        self.assertEqual(self.money(gone), {**self.GONE, "cr equity:unidentified foundry job-1": 900})
        back = self.runs(self.seen("n", 9, ("plate", 0)), event("m", "count", 12, {"cash": [{"lot": "job-1", "amount": "850"}]}), first=first)
        self.assertEqual(self.money(back), {**self.HERE, purse: 850, "cr equity:unidentified foundry job-1": 50})
        self.assertEqual(self.marks(back, "open"), {"count :job foundry job-1": 1, "item:plate :product foundry job-1": 5})

    def test_a_job_with_several_products_is_there_as_long_as_one_is_still_to_come(self):
        first, both = self.begin(goods("plate", 5), goods("slag", 2)), {"count :job foundry job-1": 1, "item:slag :product foundry job-1": 2}
        for name, rows, marks in (("one of them", [("plate", 0)], both), ("the other is there", [("plate", 0), ("slag", 2)], both),
                                  ("nobody could see the other", [("plate", 0), ("slag", None)], both), ("none", [("plate", 0), ("slag", 0)], {})):
            with self.subTest(count=name):
                entries = self.runs(self.seen("n", 9, *rows), first=first)
                self.assertEqual((self.marks(entries, "open"), self.money(entries)), (marks, self.HERE if marks else self.GONE))
        done = event("y", "yield", 5, {"goods": [goods("plate", 5)], "left": "2"}, self.JOB)
        for rows in ([("slag", 0), ("plate", 3)], [("plate", 3), ("slag", 0)]):
            entries = self.runs(done, self.seen("n", 9, *rows), first=first)
            self.assertEqual((self.marks(entries, "open"), open_items(entries)), ({"count :job foundry job-1": 1, "item:plate :product foundry job-1": 3}, {}))
        later = self.runs(self.seen("n", 9, ("plate", 0)), self.seen("m", 12, ("slag", 0)), first=first)
        self.assertEqual((self.marks(later, "open"), self.money(later)), ({}, {"cr equity:unidentified foundry ore job-1": 600, "cr equity:unidentified foundry slag job-1": 470}))

    def test_a_job_whose_goods_have_all_arrived_may_still_have_more_to_come(self):
        done = event("y", "yield", 5, {"goods": [goods("plate", 5)], "left": "2"}, self.JOB)
        for units, plates in ((2, 2), (0, None)):
            entries = self.runs(done, self.seen("n", 9, ("plate", units)))
            self.assertEqual(self.marks(entries, "open"), {"count :job foundry job-1": 1, **({"item:plate :product foundry job-1": plates} if plates else {})})
            self.assertEqual((self.units(entries)[self.WAITS], open_items(entries)), (6, {}))

    def test_a_job_is_counted_where_it_began_and_a_trip_anywhere(self):
        there = lambda *rows, **more: self.seen("n", 9, *rows, at={"place": "borealis"}, **more)
        own = event("n", "count", 9, {"goods": [goods("ore", 0, lot="job-1", place="borealis")]})
        for name, row, item in (("not on the list", there(("plate", 0)), "plate"), ("no ore of it", there(("ore", 0)), "ore"), ("the line names the place", own, "ore")):
            with self.subTest(count=name):
                entries = self.runs(row)
                self.assertEqual((self.money(entries), self.units(entries), open_items(entries)), (self.HERE, {self.WAITS: 6, self.INSIDE: 4}, {}))
                self.assertEqual(self.marks(entries, "counted"), {f"count borealis {item} job-1": 1})
        blind = self.runs(there(("plate", None)))
        self.assertEqual((self.marks(blind, "unknown"), self.marks(blind, "open")["item:plate :product foundry job-1"]), ({"count borealis plate job-1": 1}, 5))
        for row in (("plate", 5), ("ore", 10)):
            self.refuse([START, self.BUY, self.begin(), self.USE, there(row)], "n: job-1 is at foundry, not at borealis")
        trip = event("t", "begin", 2, {"as": "run", "goods": [goods("ore", 10)], "from": self.FOUNDRY}, {"lot": "trip-1", **self.FOUNDRY})
        entries = self.book([START, self.BUY, trip, there(("ore", 9), lot="trip-1")])
        self.assertEqual(self.money(entries), {"cr asset:stock foundry ore trip-1": 900, "cr equity:unidentified foundry ore trip-1": 100})

    def test_a_ship_under_construction_is_counted_by_its_site(self):
        site = [event("s", "begin", 2, {"as": "build", "goods": [goods("ore", 4)], "from": self.FOUNDRY, "makes": [goods("hauler", 1)]}, {**self.SITE, **self.FOUNDRY}),
                event("p", "spend", 3, {"by": [{**CASH, "amount": "500"}], "into": [{"to": "slip-1", "as": "labor"}]})]
        built = event("y", "yield", 12, {"used": [goods("ore", 4)], "plant": [{"lot": "ship-1", "item": "hauler"}], "final": True}, self.SITE)
        rest, look = {"cr asset:stock foundry ore": 600}, lambda units: self.seen("n", 9, ("hauler", units), lot="slip-1")
        there = {"cr asset:stock foundry ore": 1000, "cr asset:plant:building:labor foundry slip-1": 500}
        for units, money in ((1, there), (0, {**rest, "cr equity:unidentified foundry ore slip-1": 400, "cr equity:unidentified foundry hauler slip-1": 500})):
            with self.subTest(units=units):
                self.assertEqual(self.money(self.book([START, self.BUY, *site, look(units)])), money)
                ready = self.book([START, self.BUY, *site, look(units), built])
                self.assertEqual((self.money(ready), self.units(ready, "hauler")), ({**rest, "cr asset:plant foundry hauler ship-1": 900}, {"item:hauler in:made foundry ship-1": -1, "item:hauler held:service foundry ship-1": 1}))
                self.assertEqual((self.marks(ready, "open"), open_items(ready)), ({}, {}))

    def test_a_missing_job_is_given_up_without_a_record(self):
        gone, typed = self.seen("n", 9, ("plate", 0)), {"evidence": False}
        close = event("g", "close", 20, {"into": [{"as": "shrinkage"}]}, self.JOB, **typed)
        waiting = event("a", "lose", 20, {"cause": "shrinkage", "goods": [goods("ore", 6)], "from": self.JOB}, **typed)
        entries = self.runs(gone, waiting, close)
        self.assertEqual((self.money(entries), open_items(entries)), ({"cr expense:shrinkage ore": 600, "cr expense:shrinkage foundry job-1": 470}, {}))
        self.assertEqual(self.units(entries), {"item:ore out:lost foundry": 6, "item:ore out:lost foundry job-1": 4})
        lines = [event("a", "lose", 20, {"cause": "shrinkage", "goods": [goods("ore", 10, of="n", lot="job-1", place="foundry")]}, **typed),
                 event("g", "spend", 20, {"by": [{"as": "gap", "of": "n", "lot": "job-1", "item": "plate", "place": "foundry", "amount": "470"}], "into": [{"as": "shrinkage"}]}, **typed)]
        entries = self.runs(gone, *lines)
        self.assertEqual((self.money(entries), open_items(entries)), ({"cr expense:shrinkage foundry ore job-1": 600, "cr expense:shrinkage": 470}, {}))

    def test_a_job_that_nobody_saw_begin_is_counted_once_somebody_says_what_it_makes(self):
        ends = event("y", "yield", 12, {"goods": [goods("plate", 5)], "final": True}, {**self.JOB, **self.FOUNDRY})
        plan = event("a", "amend", 9, {"makes": [goods("plate", 5)]}, {**self.JOB, **self.FOUNDRY})
        look = self.seen("n", 9, ("plate", 4), at=self.FOUNDRY)
        self.refuse([START, look, ends], "n: job-1 holds no plate, and nobody said that any is to come. Say it in makes")
        entries = self.book([START, look, plan, ends])
        self.assertEqual(self.units(entries, "plate"), {"item:plate in:made foundry job-1": -5, "item:plate held:free foundry": 5})
        self.assertEqual(([entry["id"] for entry in entries], self.marks(entries, "open")), (["start", "n", "a", "n/r2", "y"], {}))
        self.assertEqual(self.marks(entries, "counted"), {"count foundry plate job-1": 1})
        nothing = self.book([START, self.seen("n", 5, ("plate", 0), at=self.FOUNDRY), ends])
        self.assertEqual(([entry["id"] for entry in nothing], self.marks(nothing, "counted")), (["start", "n", "y"], {"count foundry plate job-1": 1}))
        self.assertEqual(self.units(nothing, "plate"), {"item:plate in:made foundry job-1": -5, "item:plate held:free foundry": 5})
        purse = self.book([START, event("n", "count", 9, {"cash": [{"lot": "job-1", "amount": "80"}]}, self.FOUNDRY), {**ends, "data": {"goods": [goods("plate", 5)], "left": "1"}}])
        self.assertEqual(self.money(purse), {"cr asset:restricted foundry job-1": 80, "cr equity:unidentified foundry job-1": -80})

    def test_a_beginning_that_comes_to_light_late_changes_what_a_count_said(self):
        plan = event("a", "amend", 5, {"makes": [goods("plate", 3), goods("slag", 2)]}, self.JOB)
        some = event("y", "yield", 6, {"goods": [goods("plate", 2)], "left": "1", "to": self.FOUNDRY}, self.JOB)
        rows = [START, self.BUY, plan, some, self.seen("n", 9, ("plate", 0), ("slag", 0))]
        before, after = self.book(rows), self.book([*rows, {**self.begin(), "admittedMs": "30"}])
        self.assertEqual((self.marks(before, "open"), self.units(before)), ({}, {"item:ore held:free foundry": 10}))
        self.assertEqual((self.marks(after, "open"), self.units(after)), ({}, {self.LOST: 10}))
        self.assertEqual(self.money(after)["cr equity:unidentified foundry ore job-1"], 1000)

    def test_what_a_count_of_a_job_cannot_say(self):
        bare = event("j", "begin", 2, {"as": "build"}, {**self.JOB, **self.FOUNDRY})
        rows = [START, self.BUY, self.begin(), self.USE]
        for name, before, row, words in (
                ("a part of what is in work", rows, self.seen("n", 9, ("ore", 6)), "job-1 has 4 ore in work. Count all 10, or what is still to come"),
                ("none of what is in work", rows, self.seen("n", 9, ("ore", 0)), "job-1 has 4 ore in work. Count all 10"),
                ("something that it does not make", rows, self.seen("n", 9, ("slag", 1)), "job-1 holds no slag, and nobody said that any is to come. Say it in makes"),
                ("a site that says nothing", [START, bare], self.seen("n", 9, ("hauler", 1)), "job-1 holds no hauler, and nobody said"),
                ("a site that says nothing, gone", [START, bare], self.seen("n", 9, ("hauler", 0)), "job-1 holds no hauler, and nobody said"),
                ("a site that says nothing, missed", [START, bare], self.gap("n", 9, "missing", ("hauler", 1)), "job-1 holds no hauler, and nobody said"),
                ("gone with something in it", rows, self.seen("n", 9, ("plate", 0), ("ore", 10)), "This count says that job-1 is gone and that something is in it"),
                ("gone with money in it", rows, event("n", "count", 9, {"goods": [goods("plate", 0, lot="job-1")], "cash": [{"lot": "job-1", "amount": "5"}]}), "This count says that job-1 is gone"),
                ("a part of it is missing", rows, self.gap("n", 9, "missing", ("plate", 3)), "job-1 is missing or back as a whole: all 5 plate, or none"),
                ("more than waits is missing", rows, self.gap("n", 9, "missing", ("ore", 7)), "job-1 is missing or back as a whole: all 10 ore, or none"),
                ("two stories in one gap", rows, self.gap("n", 9, "missing", ("plate", 5), ("ore", 9)), "job-1 is missing or back as a whole: all 10 ore, or none"),
                ("a part of it is back", [*rows, self.gap("m", 8, "missing", ("plate", 5))], self.gap("n", 9, "found", ("plate", 4)), "job-1 is missing or back as a whole: all 5 plate, or none"),
                ("found although it runs", rows, self.gap("n", 9, "found", ("plate", 5)), "job-1 is not missing. Count what is still to come, or tell with yield what it has made")):
            with self.subTest(mistake=name):
                self.refuse([*before, row], f"n: {words}")

    def test_what_waits_in_a_job_is_missed_and_found_like_goods_on_a_shelf(self):
        for name, row, left in (("missing", self.gap("n", 9, "missing", ("ore", 5)), 1), ("found", self.gap("n", 9, "found", ("ore", 5)), 11)):
            with self.subTest(gap=name):
                entries = self.runs(row)
                self.assertEqual({key: value for key, value in self.units(entries).items() if "held:" in key}, {self.WAITS: left, self.INSIDE: 4})
                self.assertEqual(self.marks(entries, "open"), {"count :job foundry job-1": 1, "item:plate :product foundry job-1": 5})
        entries = self.book([START, self.BUY, self.begin(), self.gap("n", 9, "missing", ("ore", 12))])
        self.assertEqual((self.units(entries), self.marks(entries, "open")), ({"item:ore in:found foundry job-1": -2, self.LOST: 12}, {"count :job foundry job-1": 1, "item:plate :product foundry job-1": 5}))

    def test_what_once_waited_in_a_job_can_be_seen_there_again(self):
        none, some = self.seen("n", 9, ("ore", 0)), self.seen("m", 12, ("ore", 7))
        moved = event("x", "move", 9, {"goods": [goods("ore", 10)], "from": self.JOB, "to": self.FOUNDRY})
        for name, row, wanted in (
                ("counted as missing", none, {self.LOST: 10, "item:ore in:found foundry job-1": -7, self.WAITS: 7}),
                ("moved out", moved, {"item:ore held:free foundry": 10, "item:ore in:found foundry job-1": -7, self.WAITS: 7})):
            with self.subTest(before=name):
                self.assertEqual(self.units(self.book([START, self.BUY, self.begin(), row, some])), wanted)
                never = event("j", "begin", 2, {"as": "job", "makes": [goods("plate", 5)]}, {**self.JOB, **self.FOUNDRY})
                self.refuse([START, self.BUY, never, some], "m: job-1 holds no ore, and nobody said that any is to come. Say it in makes")
        put = event("x", "move", 3, {"goods": [goods("ore", 7)], "from": self.FOUNDRY, "to": self.JOB})
        self.assertEqual(self.units(self.book([START, self.BUY, never, put, some])), {"item:ore held:free foundry": 3, self.WAITS: 7})
        taken_back = event("no", "void", 3, {}, known=20, revision=2, corrects="x")
        self.refuse([START, self.BUY, never, put, taken_back, {**some, "admittedMs": "30"}], "m: job-1 holds no ore, and nobody said that any is to come")

    def test_goods_under_the_name_of_what_begins_go_into_it(self):
        store, named = {"place": "foundry"}, lambda item, units, lot: goods(item, units, 300, lot=lot)
        drone = [event("b", "buy", 1, {"goods": [named("drone", 1, "drone-1")], "by": [CASH]}, store),
                 event("d", "begin", 2, {"as": "plant", "goods": [goods("drone", 1, lot="drone-1")], "from": store}, {"lot": "drone-1", **store})]
        self.assertEqual(self.money(self.book([START, *drone])), {"cr asset:plant foundry drone drone-1": 300})
        kit = [event("b", "buy", 1, {"goods": [named("ore", 10, "job-1"), goods("ore", 2, 90)], "by": [CASH]}, store),
               event("j", "begin", 2, {"as": "job", "goods": [goods("ore", 6, lot="job-1")], "from": store}, {**self.JOB, **store})]
        entries = self.book([START, *kit])
        self.assertEqual(self.units(entries), {"item:ore held:free foundry job-1": 4, "item:ore held:reserved foundry job-1": 6, "item:ore held:free foundry": 2})
        self.assertEqual(self.money(entries), {"cr asset:stock foundry ore job-1": 120, "cr asset:stock foundry ore": 180 + 90})

    def test_nothing_is_counted_before_it_begins(self):
        look = lambda item, units, lot: event("n", "count", 1, {"goods": [goods(item, units, lot=lot)]}, self.FOUNDRY)
        ship, by = {"lot": "ship-1", "item": "hauler"}, {"by": [CASH]}
        for name, count, row, words in (
                ("a job", look("plate", 5, "job-1"), event("x", "begin", 5, {"as": "job", "makes": [goods("plate", 5)]}, {**self.JOB, **self.FOUNDRY}), "5 plate as job-1"),
                ("a ship", look("hauler", 1, "ship-1"), event("x", "buy", 5, {"plant": [{**ship, "amount": "500"}], **by}, self.FOUNDRY), "1 hauler as ship-1"),
                ("a drone from another shelf", look("drone", 1, "drone-1"), event("x", "begin", 5, {"as": "plant", "goods": [goods("drone", 1)], "from": self.FOUNDRY}, {"lot": "drone-1", **self.FOUNDRY}), "1 drone as drone-1")):
            with self.subTest(thing=name):
                self.refuse([START, count, row], f"x: A shelf holds {words} already. Nothing can be counted before it begins")
        undated = event("x", "buy", None, {"plant": [{**ship, "amount": "500"}], **by}, self.FOUNDRY, seen=5)
        self.assertEqual(open_items(self.book([START, look("hauler", 1, "ship-1"), undated])), {})


class Unseen(Case):
    AURORA, BOREALIS, FOUNDRY, JOB = {"place": "aurora"}, {"place": "borealis"}, {"place": "foundry"}, {"lot": "job-1"}
    FEE, BROUGHT = [{**CASH, "amount": "70"}], {"goods": [goods("plate", 10)], "final": True}
    ORE = event("ore", "buy", 1, {"goods": [goods("ore", 20, 200)], "by": [CASH]}, {**FOUNDRY, "party": "vega"})
    PAID = event("p", "spend", 3, {"by": FEE, "into": [{"to": "job-1", "as": "labor"}]})
    PUT = event("u", "use", 4, {"goods": [goods("ore", 10)], "into": [{"to": "job-1"}]}, FOUNDRY)
    MADE = event("y", "yield", 9, BROUGHT, {**JOB, **FOUNDRY, "purpose": "plates"})

    def ship(self, **rest):
        return {"lot": "ship-1", "item": "hauler", **rest}

    def sold(self, name="s", time=9, amount=10000, **rest):
        return event(name, "sell", time, {"plant": [self.ship(amount=str(amount))], "by": [CASH]}, {**self.AURORA, "party": "vega"}, **rest)

    def bought(self, name="b", time=1, amount=8000, **rest):
        return event(name, "buy", time, {"plant": [self.ship(amount=str(amount))], "by": [CASH]}, {**self.AURORA, "party": "kestrel"}, **rest)

    def moved(self, name="m", time=3, **ship):
        return event(name, "move", time, {"plant": [self.ship(**ship)], "to": self.BOREALIS}, self.AURORA)

    def money(self, *rows, **policy):
        return {key[3:]: amount for key, amount in balances(self.book([START, *rows], **policy), {"cr"}).items() if key != "cr equity:opening"}

    def units(self, *rows, unit="hauler", **policy):
        left = balances(self.book([START, *rows], **policy), {f"item:{unit}", f"unpriced:{unit}"})
        named = lambda head: {key.split(" ", 1)[1]: amount for key, amount in left.items() if key.startswith(head) and "memo:" not in key}
        return named("item:"), named("unpriced:")

    def result(self, *rows):
        return -sum(amount for key, amount in self.money(*rows).items() if key.startswith(("revenue:", "expense:")))

    def test_a_ship_that_nobody_saw_come_was_there_all_along(self):
        late, soon = self.bought(time=None, seen=30, known=30), self.bought(time=None, seen=3, known=3)
        self.assertEqual([self.result(self.bought(), self.sold()), self.result(self.sold()), self.result(late, self.sold()), self.result(soon, self.sold())], [10000 - 8000, 10000, 10000, 10000])
        for rows in ([self.sold()], [self.sold(), late], [soon, self.sold()]):
            with self.subTest(events=len(rows), known=rows[0]["admittedMs"]):
                self.assertEqual(self.money(*rows), {"asset:cash treasury": 110000, "revenue:gain aurora hauler ship-1 vega": -10000})
                self.assertEqual(self.units(*rows), ({"in:found aurora ship-1": -1, "out:sold aurora ship-1 vega": 1},) * 2)
        found = self.book([START, self.sold()])[-1]["moves"][:2]
        self.assertEqual([(move["unit"], move["basis"], move["clears"]) for move in found], [("item:hauler", "unexplained", None), ("unpriced:hauler", "unexplained", None)])
        self.assertEqual(open_items(self.book([START, self.sold(), late])), {})

    def test_an_unseen_ship_is_found_at_its_first_use(self):
        cash, there = {"asset:cash treasury": 100000}, {"in:found aurora ship-1": -1}
        nowhere, party = {"in:found ship-1": -1}, {**self.AURORA, "party": "vega"}
        loan = event("l", "collect", 2, {"from": [{"as": "borrowed"}], "to": [{**CASH, "amount": "500"}]}, {"lot": "loan-1", "party": "bank"})
        lasers = event("k", "buy", 2, {"goods": [goods("laser", 2, 1000)], "by": [CASH]}, self.AURORA)
        fit = lambda units, start, end: event("x", "move", 3, {"goods": [goods("laser", units)], "from": start, "to": end})
        named, inside = self.moved("z", 90), {"lot": "ship-1"}
        came = event("g", "gain", None, {"how": "given", "plant": [self.ship(amount=None)]}, self.AURORA, seen=1, known=1)
        seen = lambda place, units=1: event("n", "count", 3, {"goods": [goods("hauler", units, lot="ship-1")]}, place)
        for name, rows, units, money in (
                ("moved", [self.moved()], {**there, "held:service borealis ship-1": 1}, cash),
                ("flown", [event("x", "wear", 3, {"units": "5", "into": [{"as": "wear"}]}, {**inside, "item": "hauler"})], {**nowhere, "held:service ship-1": 1}, cash),
                ("repaired", [event("x", "spend", 3, {"by": [{**CASH, "amount": "500"}], "into": [{"to": "ship-1"}]}), named], {**nowhere, "held:service borealis ship-1": 1}, {"asset:cash treasury": 99500, "asset:plant borealis hauler ship-1": 500}),
                ("sent on a trip", [event("x", "begin", 3, {"as": "run", "with": "ship-1"}, {"lot": "trip-1", **self.AURORA}), named], {**there, "held:service borealis ship-1": 1}, cash),
                ("lost", [event("x", "lose", 3, {"cause": "raid", "plant": [self.ship()]}, self.AURORA)], {**there, "out:lost aurora ship-1": 1}, cash),
                ("given away", [event("x", "close", 3, {"into": [{"as": "aid"}]}, {**inside, **party, "item": "hauler"})], {**there, "out:given aurora ship-1 vega": 1}, cash),
                ("swapped", [event("x", "buy", 3, {"goods": [goods("plate", 4)], "give": [{**inside, "item": "hauler"}]}, party)], {**there, "out:sold aurora ship-1 vega": 1}, cash),
                ("scrapped", [came, event("x", "close", 3, {"into": [{"as": "disposal"}]}, {**inside, **self.AURORA})], {**there, "out:used aurora ship-1": 1}, cash),
                ("taken apart", [came, event("x", "yield", 3, {"goods": [goods("steel", 5)], "to": self.AURORA, "final": True}, {**inside, **self.AURORA})], {**there, "out:spent aurora ship-1": 1}, cash),
                ("put back on the shelf", [came, event("x", "close", 3, {"to": self.AURORA}, {**inside, **self.AURORA})], {**there, "held:free aurora": 1}, cash),
                ("sent on a trip and put on the shelf", [event("x", "begin", 3, {"as": "run", "with": "ship-1"}, {"lot": "trip-1", **self.AURORA}), event("y", "yield", 4, {
                    "goods": [goods("ore", 5)], "to": self.AURORA, "final": True}, {"lot": "trip-1"}), event("z", "close", 9, {"to": self.AURORA}, {**inside, **self.AURORA, "item": "hauler"})], {**there, "held:free aurora": 1}, cash),
                *((f"given a new {name}", [event("x", "amend", 3, terms, {**inside, "item": "hauler"}), event("z", "close", 9, {"to": self.AURORA}, inside)], {**nowhere, "held:free aurora": 1}, cash)
                  for name, terms in (("life", {"life": {"in": "jumps", "units": "10"}}), ("last value", {"residual": "200"}))),
                ("counted and moved without its kind", [seen(self.AURORA), event("x", "move", 5, {"plant": [inside], "to": self.BOREALIS}, self.AURORA)], {**there, "held:service borealis ship-1": 1}, cash),
                ("counted at another place", [seen(self.BOREALIS), self.sold()], {"in:found borealis ship-1": -1, "out:sold borealis ship-1 vega": 1}, {"asset:cash treasury": 110000, "revenue:gain borealis hauler ship-1 vega": -10000}),
                ("counted and scrapped", [came, seen(self.AURORA), event("x", "close", 5, {"into": [{"as": "disposal"}]}, inside)], {**there, "out:used aurora ship-1": 1}, cash),
                ("fitted", [lasers, fit(2, self.AURORA, inside), named], {**nowhere, "held:service borealis ship-1": 1}, {"asset:cash treasury": 99000, "asset:plant borealis laser ship-1": 1000}),
                ("pledged", [loan, event("x", "amend", 3, {"pledged": ["ship-1"]}, {"lot": "loan-1"}), named], {**nowhere, "held:service borealis ship-1": 1}, {"asset:cash treasury": 100500, "liability:borrowed loan-1 bank": -500})):
            with self.subTest(use=name):
                self.assertEqual(self.units(*rows), (units, units))
                self.assertEqual(self.money(*rows), money)
        self.refuse([START, seen(self.AURORA, 2), self.sold()], "s: ship-1 has not begun")

    def test_an_unseen_ship_goes_back_for_the_one_that_comes_in_the_same_moment(self):
        party, ties = {**self.AURORA, "party": "vega"}, [{"id": "vega", "kind": "independent"}]
        comes = event("b", "buy", 9, {"plant": [{"lot": "ship-2", "item": "hauler", "amount": "8000"}], "by": [CASH]}, party)
        later = [self.bought("c", 12), event("d", "amend", 20, {"life": {"in": "jumps", "units": "10"}}, {"lot": "ship-1", **self.FOUNDRY})]
        job = event("j", "begin", 9, {"as": "job", "goods": [goods("ore", 5)], "from": self.AURORA}, {**self.JOB, **self.AURORA})
        waits = [job, {**comes, "data": {**comes["data"], "goods": [goods("gas", 1, 0, lot="job-1")]}}]
        ways = (("at once", [comes]), ("with goods for a job whose ore nobody saw come", waits))
        for name, (way, buys), known in product(("a", "z"), ways, (None, "30")):
            with self.subTest(sale=name, bought=way, known=known):
                rows = [{**row, "admittedMs": known or row["admittedMs"]} for row in (self.sold(name, 9, 500), *buys, *later)]
                self.assertEqual(self.units(*rows, parties=ties), (
                    {"in:found aurora ship-1": -1, "in:bought aurora ship-2 vega": -1, "in:bought aurora ship-1 vega": 1, "held:service aurora ship-2": 1, "in:bought aurora ship-1 kestrel": -1, "held:service aurora ship-1": 1},
                    {"in:found aurora ship-1": -1, "held:service aurora ship-2": 1}))
                self.assertEqual(self.money(*rows, parties=ties), {"asset:cash treasury": 100000 - 8000 + 500 - 8000, "expense:other aurora hauler ship-1 vega": 8000 - 500, "asset:plant aurora hauler ship-1": 8000})

    def test_an_unseen_ship_is_found_once(self):
        flown = lambda name, time: event(name, "wear", time, {"units": "5", "into": [{"as": "wear"}]}, {"lot": "ship-1"})
        counted = event("n", "count", 3, {"goods": [goods("hauler", 1, lot="ship-1")]}, self.AURORA)
        trip = event("t", "begin", 9, {"as": "run", "with": "ship-1"}, {"lot": "trip-1", **self.AURORA})
        for name, rows, place in (("flown twice", [flown("w", 3), flown("x", 4), self.sold()], ""), ("moved", [self.moved(), self.sold()], "aurora "), ("counted", [counted, self.sold()], "aurora "),
                                  ("on a trip and flown in one moment", [trip, flown("w", 9), self.sold(time=12)], "aurora "), ("flown and on a trip in one moment", [trip, flown("a", 9), self.sold(time=12)], "")):
            for pools in ("place", "entity"):
                with self.subTest(use=name, pools=pools):
                    (units, blank), end = self.units(*rows, pools=pools), "borealis" if name == "moved" else "aurora"
                    self.assertEqual(units, blank)
                    self.assertEqual(units, {f"in:found {place}ship-1": -1, f"out:sold {end} ship-1 vega": 1})
        off = event("x", "move", 3, {"goods": [goods("laser", 1)], "from": {"lot": "ship-1"}, "to": self.AURORA})
        self.assertEqual(self.units(off, self.moved("z", 9), unit="laser"), ({"in:found ship-1": -1, "held:free aurora": 1},) * 2)

    def test_a_ship_whose_life_nobody_knows_wears_nothing(self):
        flown = event("w", "wear", 3, {"units": "5", "into": [{"as": "wear"}]}, {"lot": "ship-1"})
        known = event("v", "amend", 4, {"life": {"in": "jumps", "units": "10"}}, {"lot": "ship-1"})
        fixed = event("f", "spend", 5, {"by": [{**CASH, "amount": "600"}], "into": [{"to": "ship-1"}]})
        later = {**flown, "id": "w2", "effectiveMs": "6", "observedMs": "6", "admittedMs": "6"}
        entries = self.book([START, flown, self.sold()])
        self.assertEqual([entry["id"] for entry in entries], ["start", "w", "s"])
        self.assertEqual({move["unit"] for move in entries[1]["moves"]}, {"item:hauler", "unpriced:hauler"})
        self.assertEqual(self.money(flown, known, fixed, later, self.moved("z", 90))["expense:wear ship-1"], 600 * 5 // 10)
        self.assertEqual(self.money(flown, fixed, later, self.moved("z", 90)), {"asset:cash treasury": 99400, "asset:plant borealis hauler ship-1": 600})
        self.refuse([START, self.bought(), flown], "w: ship-1 has no stated life")

    def test_a_job_that_nobody_saw_begin_costs_what_was_told(self):
        left = self.money(self.ORE, self.PAID, self.PUT, self.MADE)
        self.assertEqual(left, {"asset:cash treasury": 100000 - 200 - 70, "asset:stock foundry ore": 200 - 100, "asset:stock foundry plate": 100 + 70})
        self.assertEqual(self.units(self.ORE, self.PAID, self.PUT, self.MADE, unit="plate"), ({"in:made foundry job-1 plates": -10, "held:free foundry": 10},) * 2)
        self.assertEqual(self.units(self.ORE, self.PAID, self.PUT, self.MADE, unit="ore"), ({"in:bought foundry vega": -20, "held:free foundry": 10, "out:spent foundry job-1 plates": 10}, {}))
        works = {"asset:wip:labor foundry job-1": 70, "asset:wip foundry job-1": 100}
        entries = self.book([START, self.ORE, self.PAID, self.PUT, self.MADE])
        self.assertEqual({key: amount for key, amount in balances(entries[:-1]).items() if "job-1" in key}, {
            **{f"cr {key}": amount for key, amount in works.items()}, "item:ore held:job foundry job-1": 10, "count memo:open:job foundry job-1 plates": 1, "count memo:contra job-1": -1})
        self.assertEqual([move["basis"] for move in entries[2]["moves"] if move["unit"] == "count"], ["unexplained"])
        part = lambda name, time, units, **end: event(name, "yield", time, {"goods": [goods("plate", units)], **end}, {**self.JOB, **self.FOUNDRY})
        half = self.book([START, self.ORE, self.PUT, part("y1", 5, 4, left="6"), part("y2", 9, 6, final=True)])
        self.assertEqual([balances(half[:end])["cr asset:stock foundry plate"] for end in (-1, None)], [40, 100])
        less = event("i", "impair", 4, {"cause": "price", "plant": [{"lot": "job-1", "amount": "30"}]})
        self.assertEqual(self.money(self.PAID, less, self.MADE), {"asset:cash treasury": 99930, "asset:stock foundry plate": 70 - 30, "expense:impairment:price foundry job-1 plates": 30})
        water = event("y", "yield", 9, {"used": [goods("water", 10)], "goods": [goods("plate", 10)], "to": self.AURORA, "final": True}, self.JOB)
        self.assertEqual((self.money(water), self.result(water)), ({"asset:cash treasury": 100000}, 0))
        self.assertEqual([self.units(water, unit=unit)[0] for unit in ("water", "plate")], [{"in:found job-1": -10, "out:spent job-1": 10}, {"in:made aurora job-1": -10, "held:free aurora": 10}])

    def test_what_comes_out_says_what_an_unseen_lot_is(self):
        paid = event("p", "spend", 3, {"by": self.FEE, "into": [{"to": "job-1"}]})
        ends = lambda **data: event("y", "yield", 5, {**data, "to": self.AURORA, "final": True}, {**self.JOB, **self.AURORA})
        for name, row, shell, waits, wanted in (
                ("made", ends(goods=[goods("plate", 10)]), "job", "asset:wip aurora job-1", {"asset:stock aurora plate": 70}),
                ("mined", ends(goods=[goods("ore", 10, how="mined")]), "run", "asset:wip job-1", {"asset:stock aurora ore": 70}),
                ("landed", ends(how="landed", goods=[goods("ore", 10)]), "run", "asset:wip job-1", {"asset:stock aurora ore": 70}),
                ("built", ends(plant=[{"lot": "dock-1", "item": "dock"}]), "build", "asset:plant:building aurora job-1", {"asset:plant aurora dock dock-1": 70})):
            with self.subTest(came=name):
                entries = self.book([START, paid, row])
                before = balances(entries[:2])
                self.assertEqual({key.split(" ")[1] for key in before if key.startswith("count memo:open")}, {f"memo:open:{shell}"})
                self.assertEqual(before[f"cr {waits}"], 70)
                self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99930, **{f"cr {key}": amount for key, amount in wanted.items()}})
        half = lambda name, time, **data: event(name, "yield", time, {**data, "to": self.AURORA}, {**self.JOB, **self.AURORA}, known=6)
        ore, plates, dock = {"goods": [goods("ore", 10, how="mined")]}, {"goods": [goods("plate", 10)]}, {"plant": [{"lot": "dock-1", "item": "dock"}]}
        for first, last, shell in ((ore, plates, "run"), (plates, ore, "run"), (dock, plates, "build"), (plates, dock, "build"), (dock, ore, "run")):
            with self.subTest(first=first, last=last):
                entries = self.book([START, paid, half("y", 5, **first, left="10"), half("z", 6, **last, final=True)])
                self.assertEqual({key.split(" ")[1] for key in balances(entries[:2]) if key.startswith("count memo:open")}, {f"memo:open:{shell}"})
        self.refuse([START, paid], "p: job-1 has not begun")
        self.refuse([START, paid, event("c", "close", 5, {"into": [{"as": "waste"}]}, self.JOB)], "p: job-1 has not begun")
        self.refuse([START, event("m", "move", 3, {"plant": [{"lot": "ship-1"}], "to": self.BOREALIS}, self.AURORA)], "m: ship-1 has not begun")
        self.refuse([START, event("w", "wear", 3, {"units": "5"}, {"lot": "ship-1"})], "w: ship-1 has not begun")
        trip = event("t", "begin", 2, {"as": "run", "with": "ship-1"}, {"lot": "trip-1", **self.AURORA})
        self.refuse([START, trip], "t: ship-1 is no ship or machine of these books")
        self.assertEqual(self.units(trip, self.sold())[0], {"in:found aurora ship-1": -1, "out:sold aurora ship-1 vega": 1})

    def test_the_first_event_about_a_job_says_where_and_what_for(self):
        look = event("a", "amend", 4, {"committed": "30"}, {**self.JOB, **self.AURORA, "purpose": "shop"}, known=30)
        entries = self.book([START, self.PAID, self.MADE, look])
        self.assertEqual([entry["id"] for entry in entries], ["start", "p", "y", "p/r2", "a", "y/r2"])
        self.assertEqual([entry["evidence"] for entry in entries[3:]], [["a", "receipt-a"], ["receipt-a"], ["a", "receipt-a"]])
        mark = lambda some: {key.split(" ", 2)[2]: amount for key, amount in balances(some, {"count"}).items() if "memo:open:job" in key}
        self.assertEqual([mark(entries[:end]) for end in (2, 3)], [{"foundry job-1 plates": 1}, {}])
        dated = lambda time: [entry for entry in entries if int(entry["effectiveMs"]) <= time]
        self.assertEqual((mark(dated(3)), balances(dated(3))["cr asset:wip:labor aurora job-1"], mark(entries)), ({"aurora job-1 shop": 1}, 70, {}))
        self.assertEqual(balances(entries)["cr asset:stock foundry plate"], 70)
        trip = self.book([START, event("p", "spend", 3, {"by": self.FEE, "into": [{"to": "trip-1"}]}), event("y", "yield", 5, {"goods": [goods("ore", 5, how="mined")], "to": self.AURORA, "final": True}, {"lot": "trip-1", **self.AURORA, "purpose": "mine"})])
        self.assertEqual({key for key in balances(trip[:2]) if "trip-1" in key and "contra" not in key}, {"cr asset:wip trip-1", "count memo:open:run trip-1 mine"})

    def test_a_lot_that_began_later_was_not_there_before(self):
        begin = event("o", "begin", 12, {"as": "job"}, {**self.JOB, **self.FOUNDRY})
        self.refuse([START, self.MADE, begin], "y: job-1 has not begun")
        self.refuse([START, self.moved(), self.bought(time=8)], "m: ship-1 has not begun")
        self.refuse([START, event("l", "lose", 3, {"cause": "raid", "plant": [self.ship()]}), self.bought(time=8)], "b: ship-1 exists already")
        self.refuse([START, self.MADE, event("z", "yield", 12, self.BROUGHT, {**self.JOB, **self.FOUNDRY})], "z: job-1 is closed")
        self.refuse([START, self.MADE, event("z", "yield", 12, {"goods": [goods("plate", 1)], "left": "2"}, {**self.JOB, **self.FOUNDRY})], "z: job-1 is closed")
        again = [self.sold(), self.bought(time=12)]
        self.assertEqual(self.money(*again), {"asset:cash treasury": 102000, "revenue:gain aurora hauler ship-1 vega": -10000, "asset:plant aurora hauler ship-1": 8000})
        self.assertEqual(self.money(self.moved(), *again), {"asset:cash treasury": 102000, "revenue:gain borealis hauler ship-1 vega": -10000, "asset:plant aurora hauler ship-1": 8000})
        right = lambda time: event("r", "begin", time, {"as": "right", "cash": [{"place": "treasury", "amount": "900"}], "life": {"in": "days", "units": "30"}}, {"lot": "permit-1", "item": "dock", "party": "guild"})
        permit = event("s", "sell", 5, {"plant": [{"lot": "permit-1", "amount": "1500"}], "by": [CASH]}, {**self.AURORA, "party": "vega"})
        self.assertEqual(self.money(permit, right(9)), {"asset:cash treasury": 100600, "revenue:gain aurora dock permit-1 vega": -1500, "asset:right permit-1 guild": 900})
        self.refuse([START, permit], "s: permit-1 has not begun")

    def test_a_lot_whose_beginning_waits_is_not_found_in_the_meantime(self):
        bid = event("z", "begin", 1, {"as": "bid", "cash": [{"place": "treasury", "amount": "8000"}]}, {"lot": "bid-1"}, known=30)
        for time in (5, 9):
            with self.subTest(bought=time):
                bought = event("b", "buy", time, {"plant": [self.ship()], "by": [{"as": "escrow", "lot": "bid-1", "amount": "8000"}]}, {**self.AURORA, "party": "kestrel"})
                self.assertEqual([(entry["id"], entry["admittedMs"]) for entry in self.book([START, bought, self.sold(), bid])], [("start", "0"), ("z", "30"), ("b", "30"), ("s", "30")])
                self.assertEqual(self.money(bought, self.sold(), bid), {"asset:cash treasury": 102000, "revenue:gain aurora hauler ship-1 vega": 8000 - 10000})

    def test_a_ship_that_comes_and_leaves_twice_in_one_moment_is_found_once_more(self):
        lost = lambda name: event(name, "lose", 1, {"cause": "raid", "plant": [self.ship()]}, self.AURORA)
        gone = self.units(self.bought(), lost("l"), lost("m"))
        self.assertEqual(gone, ({"in:bought aurora ship-1 kestrel": -1, "in:found aurora ship-1": -1, "out:lost aurora ship-1": 2}, {"in:found aurora ship-1": -1, "out:lost aurora ship-1": 1}))
        back = event("s", "sell", 1, {"plant": [self.ship(amount="8000")], "by": [CASH]}, {**self.AURORA, "party": "kestrel"})
        rows = [self.bought(), lost("l"), back, event("c", "count", 1, {"goods": [goods("hauler", 1, lot="ship-1")]}, self.AURORA)]
        self.assertEqual(self.units(*rows), ({"in:found aurora ship-1": -2, "out:lost aurora ship-1": 1, "held:service aurora ship-1": 1}, {
            "in:found aurora ship-1": -2, "in:bought aurora ship-1 kestrel": 1, "held:service aurora ship-1": 1}))
        self.assertEqual(self.money(*rows), {"asset:cash treasury": 100000, "expense:loss:raid aurora hauler ship-1": 8000, "revenue:gain aurora hauler ship-1 kestrel": -8000})

    def test_a_ship_that_leaves_twice_came_back_unseen(self):
        first, twice = [self.bought(), self.sold(time=5)], {"in:bought aurora ship-1 kestrel": -1, "in:found aurora ship-1": -1}
        ended = {"sold": self.sold(time=5), "lost": event("s", "lose", 5, {"cause": "raid", "plant": [self.ship()]}), "scrapped": event("s", "close", 5, {"into": [{"as": "disposal"}]}, {"lot": "ship-1"}),
                 "given away": event("s", "close", 5, {"into": [{"as": "aid"}]}, {"lot": "ship-1", "party": "vega"})}
        gone = {"sold": "out:sold aurora ship-1 vega", "lost": "out:lost aurora ship-1", "scrapped": "out:used aurora ship-1", "given away": "out:given aurora ship-1 vega"}
        for name, end in ended.items():
            with self.subTest(first=name):
                (units, blank), money = self.units(self.bought(), end, self.sold("t")), self.money(self.bought(), end, self.sold("t"))
                self.assertEqual(units, {**twice, "out:sold aurora ship-1 vega": 1, gone[name]: 2 if name == "sold" else 1})
                self.assertEqual(blank, {"in:found aurora ship-1": -1, "out:sold aurora ship-1 vega": 1})
                self.assertEqual(money.get("asset:plant aurora hauler ship-1", 0), 0)
                self.assertEqual(-money["revenue:gain aurora hauler ship-1 vega"], 10000 + (10000 - 8000 if name == "sold" else 0))
        for name, last, out in (("lost", event("t", "lose", 9, {"cause": "raid", "plant": [self.ship()]}), "out:lost aurora ship-1"),
                                ("swapped", event("t", "buy", 9, {"goods": [goods("plate", 4)], "give": [{"lot": "ship-1"}]}, {**self.AURORA, "party": "guests"}), "out:sold aurora ship-1 guests")):
            with self.subTest(second=name):
                self.assertEqual(self.units(*first, last)[1], {"in:found aurora ship-1": -1, out: 1})
        flown = event("w", "wear", 9, {"units": "5", "into": [{"as": "wear"}]}, {"lot": "ship-1"})
        for name, row in (("moved", self.moved("w", 9)), ("flown", flown), ("paid for", event("w", "spend", 9, {"by": self.FEE, "into": [{"to": "ship-1"}]})), ("scrapped", event("w", "close", 9, {"into": [{"as": "disposal"}]}, {"lot": "ship-1"}))):
            with self.subTest(use=name):
                self.refuse([START, *first, row], "w: ship-1 is closed")
                back = self.bought("b2", None, 500, seen=30, known=30)
                self.assertEqual(self.units(*first, row, back)[0]["in:found aurora ship-1"], -1)
        late = self.book([START, *first, self.sold("t", 3, 9000, known=30)])
        self.assertEqual([(entry["id"], entry["evidence"]) for entry in late[3:]], [("t", ["receipt-t"]), ("s/r2", ["t", "receipt-t"])])
        self.assertEqual([-balances(late[:end])["cr revenue:gain aurora hauler ship-1 vega"] for end in (3, None)], [2000, 9000 - 8000 + 10000])

    def test_an_order_or_a_right_that_nobody_saw_begin_is_refused(self):
        party, lot, home = {**self.AURORA, "party": "vega"}, {"lot": "old-1"}, {"to": self.AURORA}
        ore, money = {"goods": [goods("ore", 5)]}, [{**CASH, "amount": "50"}]
        for name, kind, data, at in (
                ("a bid pays", "buy", {**ore, "by": [{"as": "escrow", "lot": "old-1", "amount": "50"}]}, party), ("a bid is over", "close", {"cash": [{"place": "treasury"}]}, lot),
                ("an ask sells", "sell", {**ore, "from": lot, "by": money}, party), ("an ask is over", "close", home, lot),
                ("goods for a contract", "move", {**ore, "from": self.AURORA, "to": lot}, None), ("a claim or a contract is over", "close", {}, lot),
                ("a box is lost", "lose", {"cause": "raid", **ore, "from": lot}, None), ("freight for a box", "spend", {"by": money, "into": [{"to": "old-1", "as": "freight"}]}, None),
                ("a right is used", "wear", {"units": "5", "into": [{"as": "upkeep"}]}, lot), ("a right ends", "close", {"into": [{"as": "other"}]}, lot),
                ("a right is sold", "sell", {"plant": [{"lot": "old-1", "amount": "50"}], "by": [CASH]}, party)):
            with self.subTest(event=name):
                self.refuse([START, event("x", kind, 5, data, at)], "x: old-1 has not begun")
        paid = self.book([START, event("x", "collect", 5, {"from": [{"as": "receivable"}], "to": money}, {**lot, "party": "vega"})])
        self.assertEqual(open_items(paid), {"x:1": ("found", 50)})

    def test_a_receipt_takes_the_finding_back(self):
        late, void = self.bought(known=30), event("v", "void", 1, {}, known=40, revision=2, corrects="b")
        entries = self.book([START, self.sold(), late, void])
        self.assertEqual([entry["id"] for entry in entries], ["start", "s", "b", "s/r2", "v", "s/r3"])
        self.assertEqual([entries[at]["evidence"] for at in (3, 5)], [["b", "receipt-b"], ["v", "receipt-v"]])
        gains = [-balances(entries[:end])["cr revenue:gain aurora hauler ship-1 vega"] for end in (2, 4, 6)]
        self.assertEqual(gains, [10000, 2000, 10000])
        self.assertEqual([balances(entries[:end]).get("item:hauler in:found aurora ship-1", 0) for end in (2, 4, 6)], [-1, 0, -1])
        begin = event("o", "begin", 2, {"as": "job"}, {**self.JOB, **self.FOUNDRY, "purpose": "plates"}, known=30)
        entries = self.book([START, self.ORE, self.PAID, self.PUT, self.MADE, begin])
        self.assertEqual([(entry["id"], entry["evidence"][:1]) for entry in entries[5:]], [("o", ["receipt-o"]), ("p/r2", ["o"]), ("y/r2", ["o"])])
        self.assertEqual([balances(entries[:end])["cr asset:stock foundry plate"] for end in (5, None)], [170, 170])
        self.assertEqual([balances(entries[:end]).get("unpriced:plate held:free foundry", 0) for end in (5, None)], [10, 0])

    def test_a_ship_is_found_when_somebody_says_what_it_is(self):
        blind = event("m", "move", 3, {"plant": [{"lot": "ship-1"}], "to": self.BOREALIS}, self.AURORA)
        entries = self.book([START, blind, self.sold(known=30)])
        self.assertEqual([(entry["id"], entry["admittedMs"]) for entry in entries], [("start", "0"), ("m", "30"), ("s", "30")])
        self.assertEqual(balances(entries)["item:hauler in:found aurora ship-1"], -1)
        trip = event("t", "begin", 3, {"as": "run", "with": "ship-1"}, {"lot": "trip-1", **self.AURORA})
        over = event("e", "yield", 5, {"goods": [goods("ore", 5)], "to": self.AURORA, "final": True}, {"lot": "trip-1"})
        self.assertEqual(self.units(trip, over, self.sold())[0], {"in:found aurora ship-1": -1, "out:sold aurora ship-1 vega": 1})

    def test_an_event_without_a_time_asks_what_was_there_then(self):
        late = lambda kind, data, at=None, known=20: event("x", kind, None, data, at, seen=known, known=known)
        begin, shut = event("o", "begin", 1, {"as": "job"}, {**self.JOB, **self.FOUNDRY}), event("c", "close", 5, {}, self.JOB)
        cost, ore = {"by": self.FEE, "into": [{"to": "job-1", "as": "labor"}]}, {"goods": [goods("ore", 5)], "into": [{"to": "job-1"}]}
        sale, buy = {"plant": [self.ship(amount="500")], "by": [CASH]}, {"plant": [self.ship(amount="500")], "by": [CASH]}
        party, gone = {**self.AURORA, "party": "vega"}, event("n", "count", 3, {"goods": [goods("hauler", 0, lot="ship-1")]})
        bid = [event("q", "begin", 1, {"as": "bid", "cash": [{"place": "treasury", "amount": "50"}]}, {"lot": "bid-1"}), event("z", "close", 3, {"cash": [{"place": "treasury"}]}, {"lot": "bid-1"})]
        for name, before, row, wanted in (
                ("a cost of a finished job", [begin, shut], late("spend", cost), {"asset:cash": -70, "asset:wip:labor": 70}),
                ("goods for a finished job", [self.ORE, begin, shut], late("use", ore, self.FOUNDRY), {"asset:stock": -50, "asset:wip": 50}),
                ("sold when it was sold already", [self.bought(), self.sold(time=5)], late("sell", sale, party), {"asset:cash": 500, "revenue:gain": -500}),
                ("sold when it is missing", [self.bought(), gone], late("sell", sale, party), {"asset:cash": 500, "revenue:gain": -500}),
                ("sold while it is there", [self.bought()], late("sell", sale, party), {"asset:cash": 500, "asset:plant": -8000, "expense:impairment:disposal": 7500}),
                ("bought when it is there", [self.bought()], late("buy", buy, party), {"asset:cash": -500, "asset:plant": 500}),
                ("paid out of an order that is over", bid, late("buy", {"goods": [goods("ore", 5)], "by": [{"as": "escrow", "lot": "bid-1", "amount": "50"}]}, party), {"asset:restricted": -50, "asset:stock": 50})):
            with self.subTest(event=name):
                alone, entries = self.book([START, *before]), self.book([START, *before, row])
                self.assertEqual(entries[:-1], alone)
                self.assertEqual((entries[-1]["id"], entries[-1]["effectiveMs"]), ("x", None))
                self.assertEqual({move["unit"] for move in entries[-1]["moves"] if not move["unit"].startswith(("item:", "unpriced:"))}, {"cr"})
                told = defaultdict(int)
                for move in [move for move in entries[-1]["moves"] if move["unit"] == "cr"]:
                    told[move["from"]["account"]] -= int(move["amount"])
                    told[move["to"]["account"]] += int(move["amount"])
                self.assertEqual(dict(told), wanted)
        self.assertEqual(self.result(self.bought(), late("buy", buy, party), self.sold(time=30)), 10000 - 8000)
        self.refuse([START, begin, shut, late("spend", cost), event("p", "spend", 30, cost)], "p: job-1 is closed")
        early = late("spend", cost, known=0)
        entries = self.book([START, early, begin])
        self.assertEqual([(entry["id"], entry["admittedMs"]) for entry in entries], [("start", "0"), ("o", "1"), ("x", "1")])
        self.refuse([START, early], "x: job-1 has not begun")
        self.refuse([START, early, event("p", "spend", 3, {"by": self.FEE, "into": [{"to": "job-2"}]})], "p: job-2 has not begun")


class Time(Case):
    def test_events_of_one_instant_have_no_order(self):
        rows = [START, event("z-buy", "buy", 5, {"goods": [goods("ore", 4, 400)], "by": [CASH]}, {"place": "quarry"}),
                event("y-move", "move", 5, {"goods": [goods("ore", 4)], "from": {"place": "quarry"}, "to": {"place": "foundry"}}),
                event("x-open", "begin", 5, {"as": "job"}, {"lot": "job-1", "place": "foundry"}),
                event("w-use", "use", 5, {"goods": [goods("ore", 4)], "from": {"place": "foundry"}}, {"lot": "job-1"}),
                event("v-done", "yield", 5, {"goods": [goods("plate", 2)], "final": True}, {"lot": "job-1"}),
                event("u-move", "move", 5, {"goods": [goods("plate", 2)], "from": {"place": "foundry"}, "to": {"place": "aurora"}}),
                event("t-open", "begin", 5, {"as": "job"}, {"lot": "job-2", "place": "aurora"}),
                event("s-use", "use", 5, {"goods": [goods("plate", 2)], "from": {"place": "aurora"}}, {"lot": "job-2"}),
                event("r-done", "yield", 5, {"goods": [goods("hull", 1)], "final": True}, {"lot": "job-2"}),
                event("q-sell", "sell", 5, {"goods": [goods("hull", 1, 900)], "by": [CASH]}, {"place": "aurora"}),
                event("a-count", "count", 5, {"goods": [goods("ore", 0), goods("hull", 1)]}, {"place": "quarry"})]
        text = self.raw(rows)
        entries = self.book(rows)
        self.assertEqual([k for k in balances(entries) if "in:found" in k], ["item:hull in:found quarry", "unpriced:hull in:found quarry"])
        self.assertEqual(balances(entries)["cr expense:goods aurora hull"], 400)
        for seed in range(5):
            random.Random(seed).shuffle(rows)
            self.assertEqual(self.raw(rows), text)

    def test_what_comes_in_counts_before_what_goes_out(self):
        rows = [
            START, event("o", "buy", 1, {"goods": [goods("water", 10, 10000)], "by": [CASH]}, {"place": "aurora"}),
            event("a", "sell", 5, {"goods": [goods("water", 4, 9000)], "by": [CASH]}, {"place": "aurora"}),
            event("z", "buy", 5, {"goods": [goods("water", 10, 14000)], "by": [CASH]}, {"place": "aurora"})]
        cells = balances(self.book(rows))
        self.assertEqual((cells["cr expense:goods aurora water"], cells["cr asset:stock aurora water"]), (4800, 19200))

    def test_the_maker_comes_before_the_user(self):
        rows = [
            START, event("s", "buy", 1, {"goods": [goods("ore", 9, 900), goods("plate", 1, 10)], "by": [CASH]}, {"place": "quarry"}),
            event("j", "begin", 2, {"as": "job"}, {"lot": "job-1", "place": "foundry"}),
            event("d", "move", 5, {"goods": [goods("ore", 9)], "from": {"place": "quarry"}, "to": {"place": "foundry"}}),
            event("c", "yield", 5, {"used": [goods("ore", 9, place="foundry")], "goods": [goods("plate", 3)], "final": True, "to": {"place": "quarry"}},
                  {"lot": "job-1"}),
            event("b", "move", 5, {"goods": [goods("plate", 4)], "from": {"place": "quarry"}, "to": {"place": "aurora"}}),
            event("a", "sell", 5, {"goods": [goods("plate", 2, 2000)], "by": [CASH]}, {"place": "aurora"})]
        entries = self.book(rows)
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 101090, "cr asset:stock aurora plate": 455,
                              "cr expense:goods aurora plate": 455, "cr revenue:goods aurora plate": -2000})
        self.expect(entries, {}, "count")
        self.assertEqual(open_items(entries), {})

    def test_each_event_of_a_moment_waits_for_what_it_needs(self):
        aurora, inside = {"place": "aurora"}, {"lot": "run-1"}
        stock = lambda item, units, amount, name="s": event(name, "buy", 1, {"goods": [goods(item, units, amount)], "by": [CASH]}, aurora)
        use = lambda name, item, units, **rest: event(name, "use", 5, {"goods": [goods(item, units)], "into": [{"as": "supplies"}], **rest}, aurora)
        run = [event("r", "begin", 1, {"as": "run"}, {**inside, **aurora}), event("f", "spend", 2, {"by": [{**CASH, "amount": "100"}], "into": [{"to": "run-1"}]})]
        ship = {"lot": "ship-1", "item": "scout", "amount": "100", "life": {"in": "jumps", "units": "10"}}
        given = {"unit": "item:ore", "amount": "5", "from": {"account": "in:given"}, "to": {"account": "held:free"}}
        worth = {"unit": "cr", "amount": "100", "from": {"account": "equity:contributed"}, "to": {"account": "asset:stock", "item": "ore"}}
        for name, rows, wanted in (
                ("a write-down waits for the sales", [
                    stock("ore", 20, 400), event("a", "impair", 5, {"goods": [goods("ore", 10, 40)]}, aurora),
                    event("b", "sell", 5, {"goods": [goods("ore", 10, 300)], "by": [CASH]}, aurora)],
                 {"expense:goods aurora ore": 200, "asset:stock aurora ore": 200, "asset:writedown aurora ore": -40}),
                ("a count waits for the sales", [
                    stock("ore", 5, 10), event("a", "count", 5, {"goods": [goods("ore", 3)]}, aurora), event("b", "sell", 5, {"goods": [goods("ore", 2, 9)], "by": [CASH]}, aurora)],
                 {"asset:stock aurora ore": 6, "expense:goods aurora ore": 4}),
                ("an explanation waits for its gap", [
                    stock("ore", 2, 5), use("c", "ore", 1), event("b", "gap", 5, {"how": "found", "cash": [{"place": "treasury", "amount": "10"}]}),
                    event("a", "sell", 5, {"goods": [goods("ore", 1, 10)], "by": [{"as": "gap", "of": "b", "place": "treasury", "amount": "10"}]}, aurora)],
                 {"expense:goods aurora ore": 3, "expense:supplies aurora ore": 2}),
                ("a trip waits for its last cost", [
                    *run, event("a", "yield", 5, {"goods": [goods("ore", 1)], "left": "1", "to": aurora}, inside),
                    event("b", "spend", 5, {"by": [{**CASH, "amount": "50"}], "into": [{"to": "run-1"}]})],
                 {"asset:stock aurora ore": 75, "asset:wip aurora run-1": 75}),
                ("wear waits for the new terms", [
                    event("s", "buy", 1, {"plant": [ship], "by": [CASH]}, aurora), event("a", "wear", 5, {"units": "5", "into": [{"as": "wear"}]}, {"lot": "ship-1"}),
                    event("b", "amend", 5, {"life": {"in": "jumps", "units": "20"}}, {"lot": "ship-1"})],
                 {"expense:wear aurora ship-1": 25}),
                ("a sale waits for goods from a closed lot", [
                    stock("ore", 5, 100), event("k", "begin", 2, {"as": "run", "goods": [goods("ore", 5)], "from": aurora}, {"lot": "trip-1", **aurora}),
                    {**stock("ore", 5, 50, "t"), "effectiveMs": "3", "observedMs": "3", "admittedMs": "3"},
                    event("a", "sell", 5, {"goods": [goods("ore", 5, 90)], "by": [CASH]}, aurora), event("b", "close", 5, {"to": aurora}, {"lot": "trip-1"})],
                 {"expense:goods aurora ore": 75, "asset:stock aurora ore": 75}),
                ("a use waits for raw goods", [
                    stock("ore", 5, 10), use("a", "ore", 5), event("b", "post", 5, {"moves": [given, worth]}, aurora)],
                 {"expense:supplies aurora ore": 55, "asset:stock aurora ore": 55}),
                ("goods set aside wait for what joins their pool", [
                    stock("ore", 10, 100), event("j", "begin", 2, {"as": "job", "goods": [goods("ore", 10)], "from": aurora}, {"lot": "job-1", **aurora}),
                    event("a", "use", 5, {"goods": [goods("ore", 10)], "from": {"lot": "job-1"}}, {"lot": "job-1"}), event("b", "buy", 5, {"goods": [goods("ore", 10, 300)], "by": [CASH]}, aurora)],
                 {"asset:wip aurora job-1": 200, "asset:stock aurora ore": 200}),
                ("a use waits for what makes a sale a return", [
                    stock("ore", 20, 400), use("a", "ore", 5), event("b", "sell", 5, {"goods": [goods("ore", 10, 60)], "by": [CASH]}, {**aurora, "party": "pilot-5"}),
                    event("c", "buy", 5, {"goods": [goods("ore", 10, 50)], "by": [CASH]}, {"place": "borealis", "party": "pilot-5"})],
                 {"expense:supplies aurora ore": 175, "asset:stock aurora ore": 175, "asset:stock borealis ore": 50, "revenue:gain aurora ore pilot-5": -10}),
                ("a circle is cut where nothing else is needed", [
                    stock("ore", 2, 5), event("a", "yield", 5, {"how": "landed", "goods": [goods("ore", 1)], "left": "1", "to": aurora}, inside),
                    event("b", "begin", 5, {"as": "run", "goods": [goods("ore", 2)], "from": aurora}, {**inside, **aurora}),
                    use("d", "ore", 1, **{"from": inside})],
                 {"asset:stock aurora ore": 3, "expense:supplies aurora ore": 2})):
            with self.subTest(case=name):
                cells = balances(self.book([START, *rows]), {"cr"})
                self.assertEqual({key: cells.get(f"cr {key}") for key in wanted}, wanted)

    def test_goods_that_are_short_are_found_only_once(self):
        foundry = {"place": "foundry"}
        rows = [event("a", "begin", 5, {"as": "job", "goods": [goods("gas", 4)], "from": foundry}, {"lot": "job-1", **foundry}),
                event("b", "begin", 5, {"as": "run", "goods": [goods("gas", 5)], "from": foundry}, {"lot": "haul-1", **foundry}),
                event("c", "yield", 5, {"how": "landed", "goods": [goods("gas", 5)], "to": foundry, "final": True}, {"lot": "haul-1"})]
        self.expect(self.book(rows), {"item:gas in:found foundry": -5, "item:gas held:free foundry": 1, "item:gas held:reserved foundry job-1": 4}, "item:gas")

    def test_a_circle_goes_by_name_and_keeps_every_centicredit(self):
        rows = [
            START, event("s", "buy", 1, {"goods": [goods("ore", 10, 1000, place="aurora"), goods("ore", 10, 2000, place="borealis")], "by": [CASH]}),
            event("a", "move", 5, {"goods": [goods("ore", 5)], "from": {"place": "aurora"}, "to": {"place": "borealis"}}),
            event("b", "move", 5, {"goods": [goods("ore", 5)], "from": {"place": "borealis"}, "to": {"place": "aurora"}})]
        self.assertEqual({key: value for key, value in balances(self.book(rows), ["cr"]).items() if "stock" in key},
                         {"cr asset:stock aurora ore": 500 + 833, "cr asset:stock borealis ore": 1667})
        named = [rows[0], rows[1], {**rows[2], "id": "y"}, {**rows[3], "id": "x"}]
        self.assertEqual({key: value for key, value in balances(self.book(named), ["cr"]).items() if "stock" in key},
                         {"cr asset:stock aurora ore": 1333, "cr asset:stock borealis ore": 1000 + 667})

    def test_costs_that_rest_on_the_order_of_a_circle_are_marked_as_estimated(self):
        stock = event("s", "buy", 1, {"goods": [goods("ore", 10, 1000, place="aurora"), goods("ore", 10, 2000, place="borealis")], "by": [CASH]})
        there = event("a", "move", 5, {"goods": [goods("ore", 5)], "from": {"place": "aurora"}, "to": {"place": "borealis"}})
        back = event("b", "move", 5, {"goods": [goods("ore", 5)], "from": {"place": "borealis"}, "to": {"place": "aurora"}})
        sold = event("c", "sell", 5, {"goods": [goods("ore", 1, 900)], "by": [CASH]}, {"place": "aurora"})
        cost = lambda rows: {(e["id"], m["basis"]) for e in self.book(rows) for m in e["moves"] if m["from"]["account"] == "asset:stock"}
        self.assertEqual(cost([START, stock, there, back, sold]), {("a", "estimated"), ("b", "estimated"), ("c", "allocated")})
        self.assertEqual(cost([START, stock, there, {**back, "effectiveMs": "6", "observedMs": "6", "admittedMs": "6"}]), {("a", "allocated"), ("b", "allocated")})

    def test_an_event_without_a_time_is_listed_and_counts_nowhere(self):
        sale = {"goods": [goods("water", 4, 600)], "by": [CASH]}
        rows = [
            START, event("b", "buy", 1, {"goods": [goods("water", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
            event("lost", "sell", None, sale, {"place": "aurora", "party": "vega"}, known=5),
            event("c", "buy", 3, {"goods": [goods("water", 10, 3000)], "by": [CASH]}, {"place": "aurora"}, known=8),
            event("gone", "void", None, {}, known=9, revision=2, corrects="lost"),
            event("sale", "sell", 4, sale, {"place": "aurora", "party": "vega"}, known=9)]
        entries = self.book(rows[:4])
        self.assertEqual([e["id"] for e in entries], ["start", "b", "lost", "c"])
        self.assertEqual((entries[2]["effectiveMs"], entries[2]["observedMs"], entries[2]["admittedMs"]), (None, None, "5"))
        self.assertEqual({(m["unit"], m["amount"], cell(entries[2], m["from"]), cell(entries[2], m["to"])) for m in entries[2]["moves"]}, {
            ("cr", "600", "revenue:goods aurora water vega", "asset:cash treasury"), ("cr", "400", "asset:stock aurora water", "expense:goods aurora water vega"),
            ("item:water", "4", "held:free aurora", "out:sold aurora vega")})
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 96000, "cr asset:stock aurora water": 4000})
        entries = self.book(rows)
        self.assertEqual([(e["id"], e["corrects"], e["effectiveMs"]) for e in entries[4:]], [("sale", None, "4"), ("gone", "lost", None)])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 96600, "cr asset:stock aurora water": 3200,
                              "cr expense:goods aurora water vega": 800, "cr revenue:goods aurora water vega": -600})
        undone = [{**e, "effectiveMs": "0"} for e in entries if e["effectiveMs"] is None]
        self.assertEqual(balances(undone), {})
        first = self.raw(rows[:3])
        self.assertEqual(first + self.raw(rows, prior=first), self.raw(rows))

    def test_an_uncertain_result_books_nothing_until_it_is_settled(self):
        at, sale = {"place": "aurora", "party": "vega", "purpose": "trade"}, {"goods": [goods("water", 4, 600)], "by": [CASH]}
        rows = [
            START, event("b", "buy", 1, {"goods": [goods("water", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
            event("s", "sell", 5, {**sale, "basis": "uncertain"}, at),
            event("n", "count", 6, {"goods": [goods("water", 6)]}, {"place": "aurora"})]
        entries = self.book(rows)
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99000, "cr asset:stock aurora water": 600,
                              "cr equity:unidentified aurora water": 400})
        self.assertEqual(balances(entries)["count memo:open:uncertain aurora s trade vega"], 1)
        settled = self.book(rows + [event("yes", "sell", 5, sale, at, known=20, revision=2, corrects="s")])
        self.expect(settled, {"cr equity:opening": -100000, "cr asset:cash treasury": 99600, "cr asset:stock aurora water": 600,
                              "cr expense:goods aurora water trade vega": 400, "cr revenue:goods aurora water trade vega": -600})
        denied = self.book(rows + [event("no", "void", 5, {}, known=20, revision=2, corrects="s")])
        self.assertEqual({key: value for key, value in balances(denied).items() if "uncertain" in key}, {})
        self.assertEqual(open_items(denied), {"n:0": ("missing", 400)})
        self.assertEqual(open_items(settled), {})

    def test_an_uncertain_return_takes_nothing_from_the_others(self):
        deal = lambda name, kind, time, amount, **more: event(name, kind, time, {"goods": [goods("plate", 10, amount)], "by": [CASH], **more}, {"place": "aurora", "party": "pilot-5"})
        used = event("a", "use", 4, {"goods": [goods("plate", 5)], "into": [{"as": "supplies"}]}, {"place": "aurora"})
        rows = [START, Friends.PLATES, deal("b", "buy", 2, 21000), used, deal("s", "sell", 4, 20000, basis="uncertain")]
        yes = {**deal("yes", "sell", 4, 20000), "admittedMs": "20", "revision": 2, "corrects": "s"}
        left = lambda rows: {key[3:]: amount for key, amount in balances(self.book(rows, parties=Friends.TIES), {"cr"}).items() if "equity:" not in key}
        self.assertEqual(left(rows), {"asset:cash treasury": 79000, "asset:stock aurora plate": 15 * 1450, "expense:supplies aurora plate": 5 * 1450})
        self.assertEqual(left([*rows, yes]), {"asset:cash treasury": 99000, "asset:stock aurora plate": 5 * 800, "expense:supplies aurora plate": 5 * 800, "expense:other aurora plate pilot-5": 1000})

    def test_a_circle_does_not_invent_a_shortage(self):
        rows = [
            event("o", "open", 0, {"goods": [goods("ore", 5, 500, place="aurora")]}),
            event("a", "buy", 5, {"goods": [goods("ore", 5, 400)], "by": [CASH]}, {"place": "aurora"}),
            event("b", "sell", 5, {"goods": [goods("ore", 5, 900)], "by": [CASH]}, {"place": "aurora"})]
        cells = balances(self.book(rows))
        self.assertEqual((cells["cr asset:cash treasury"], cells["cr expense:goods aurora ore"], cells["cr asset:stock aurora ore"]), (500, 450, 450))
        self.assertFalse([key for key in cells if "unidentified" in key or "found" in key])

    def test_a_crowded_moment_is_booked_at_once(self):
        pick, rows = random.Random(8), [START]
        for index in range(4000):
            kind, here = pick.choice(["buy", "sell", "use", "move"]), pick.choice(["aurora", "borealis", "foundry", "quarry"])
            line = goods(pick.choice(["ore", "gas", "water"]), pick.randint(1, 9), *[pick.randint(1, 9999)] * (kind in ("buy", "sell")))
            rest = {"use": {"into": [{"as": "fuel"}]}, "move": {"from": {"place": here}, "to": {"place": "quarry" if here == "aurora" else "aurora"}}}
            rows.append(event(f"e{index}", kind, 1, {"goods": [line], **rest.get(kind, {"by": [CASH]})}, {} if kind == "move" else {"place": here}))
        done = self.run_book(rows, seconds=20)
        self.assertEqual((done.returncode, len(done.stdout.splitlines())), (0, len(rows)), done.stderr)

    def test_goods_that_come_back_can_go_out_at_once(self):
        entries = self.book([
            START, event("s", "buy", 1, {"goods": [goods("plate", 6, 600)], "by": [CASH]}, {"place": "aurora"}),
            event("k", "begin", 2, {"as": "ask", "goods": [goods("plate", 6)], "from": {"place": "aurora"}}, {"lot": "ask-1", "place": "aurora"}),
            event("b", "close", 5, {"to": {"place": "aurora"}}, {"lot": "ask-1"}),
            event("a", "begin", 5, {"as": "ask", "goods": [goods("plate", 6)], "from": {"place": "aurora"}}, {"lot": "ask-2", "place": "aurora"})])
        self.expect(entries, {"item:plate in:bought aurora": -6, "item:plate held:reserved aurora ask-2": 6})

    def test_an_explanation_follows_the_revision_of_what_it_explains(self):
        rows = [
            START, event("c", "count", 5, {"cash": [{"place": "treasury", "amount": "100500"}]}),
            event("c2", "count", 5, {"cash": [{"place": "treasury", "amount": "100700"}]}, known=6, revision=2, corrects="c"),
            event("g", "earn", 5, {"services": [{"as": "berth"}], "by": [{"as": "gap", "of": "c", "place": "treasury", "amount": "600"}]}, known=8)]
        self.assertEqual(open_items(self.book(rows)), {"c2:0": ("found", 100)})
        rows[-1]["data"]["by"][0]["of"] = "c2"
        self.assertEqual(sum(size for _, size in open_items(self.book(rows)).values()), 100)

    def test_missing_goods_turn_out_to_be_moved(self):
        entries = self.book([
            START, event("b", "buy", 1, {"goods": [goods("ore", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
            event("c", "count", 5, {"goods": [goods("ore", 7, place="aurora")]}),
            event("m", "move", 5, {"goods": [goods("ore", 2, of="c", place="aurora")], "to": {"place": "borealis"}}, known=8)])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99000, "cr asset:stock aurora ore": 700,
                              "cr asset:stock borealis ore": 200, "cr equity:unidentified aurora ore": 100})
        self.assertEqual(sum(size for _, size in open_items(entries).values()), 100)

    def test_the_end_of_a_lot_comes_after_everything_that_needs_it(self):
        rows = [
            START,
            event("b", "buy", 1, {"goods": [goods("plate", 10, 1000)], "plant": [{"lot": "ship-1", "item": "scout", "amount": "900", "life": {"in": "jumps", "units": "9"}}],
                                  "by": [CASH]}, {"place": "aurora"}),
            event("o", "begin", 2, {"as": "ask", "goods": [goods("plate", 6)], "from": {"place": "aurora"}}, {"lot": "ask-1", "place": "aurora"}),
            event("a-close", "close", 5, {"to": {"place": "aurora"}}, {"lot": "ask-1"}),
            event("z-sell", "sell", 5, {"goods": [goods("plate", 2, 300)], "from": {"lot": "ask-1"}, "by": [CASH]}, {"lot": "ask-1"}),
            event("a-lose", "lose", 6, {"cause": "raid", "plant": [{"lot": "ship-1"}]}),
            event("z-wear", "wear", 6, {"units": "3", "into": [{"as": "wear"}]}, {"lot": "ship-1"})]
        entries = self.book(rows)
        self.assertEqual([e["id"] for e in entries], ["start", "b", "o", "z-sell", "a-close", "z-wear", "a-lose"])
        self.expect(entries, {
            "cr equity:opening": -100000, "cr asset:cash treasury": 98400, "cr asset:stock aurora plate": 800, "cr expense:goods aurora plate ask-1": 200,
            "cr revenue:goods aurora plate ask-1": -300, "cr expense:wear aurora ship-1": 300, "cr expense:loss:raid aurora scout ship-1": 600})

    def late(self):
        return [START, event("b", "buy", 1, {"goods": [goods("ore", 10, 1000)], "by": [CASH]}, {"place": "aurora"}),
                event("s", "sell", 5, {"goods": [goods("ore", 5, 900)], "by": [CASH]}, {"place": "aurora"}),
                event("late", "buy", 3, {"goods": [goods("ore", 10, 3000)], "by": [CASH]}, {"place": "aurora"}, known=20)]

    def test_late_evidence_appends_one_balanced_correction(self):
        entries = self.book(self.late())
        self.assertEqual([e["id"] for e in entries], ["start", "b", "s", "late", "s/r2"])
        fix = entries[-1]
        self.assertEqual((fix["effectiveMs"], fix["admittedMs"], fix["revision"], fix["corrects"], fix["evidence"]), ("5", "20", 2, "s", behind("late")))
        self.assertEqual([(m["amount"], cell(fix, m["from"]), cell(fix, m["to"])) for m in fix["moves"]],
                         [("500", "asset:stock aurora ore", "expense:goods aurora ore")])
        self.expect(entries[:3], {"cr equity:opening": -100000, "cr asset:cash treasury": 99900, "cr asset:stock aurora ore": 500,
                                  "cr expense:goods aurora ore": 500, "cr revenue:goods aurora ore": -900})
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 96900, "cr asset:stock aurora ore": 3000,
                              "cr expense:goods aurora ore": 1000, "cr revenue:goods aurora ore": -900})

    def test_a_correction_names_the_late_event_that_caused_it(self):
        aurora = {"place": "aurora"}
        deal = lambda name, kind, time, item, units, amount, **rest: event(name, kind, time, {"goods": [goods(item, units, amount)], "by": [CASH]}, aurora, **rest)
        entries = self.book([
            START, deal("ore-in", "buy", 1, "ore", 10, 100), deal("gas-in", "buy", 1, "gas", 10, 100),
            deal("ore-out", "sell", 5, "ore", 5, 90), deal("gas-out", "sell", 5, "gas", 5, 90),
            deal("late-gas", "buy", 3, "gas", 10, 300, known=20), deal("late-ore", "buy", 3, "ore", 10, 500, known=20)])
        self.assertEqual({entry["id"]: entry["evidence"] for entry in entries[-2:]}, {"gas-out/r2": behind("late-gas"), "ore-out/r2": behind("late-ore")})

    def causes(self, rows, late, **policy):
        other = event("other", "spend", 1, {"by": [{**CASH, "amount": "30"}], "into": [{"as": "other"}]})
        entries = self.book([START, *rows, *({**row, "admittedMs": str(max(50, int(row["admittedMs"])))} for row in (other, *late))], **policy)
        return {entry["id"]: (entry["evidence"], [int(move["amount"]) for move in entry["moves"]]) for entry in entries if "/" in entry["id"]}

    def test_a_correction_names_only_what_it_follows_from(self):
        aurora, kin = {"place": "aurora"}, {"parties": Friends.TIES}
        deal = lambda name, kind, time, units, amount, place="aurora", item="ore": event(name, kind, time, {"goods": [goods(item, units, amount)], "by": [CASH]}, {"place": place})
        moved = event("moved", "move", 4, {"goods": [goods("ore", 5)], "from": aurora, "to": {"place": "borealis"}})
        self.assertEqual(self.causes([deal("ore", "buy", 2, 10, 100), moved, deal("sale", "sell", 6, 5, 90, "borealis")], [deal("gas", "buy", 3, 10, 700, item="gas"), deal("late", "buy", 3, 10, 300)]),
                         {"moved/r2": (behind("late"), [50]), "sale/r2": (behind("late"), [50])})
        self.assertEqual(self.causes([deal("ore", "buy", 2, 10, 100), deal("sale", "sell", 6, 5, 90)], [event("free", "buy", 3, {"goods": [goods("ore", 10, 0)]}, aurora)]),
                         {"sale/r2": (behind("free"), [100 * 5 // 10 - 100 * 5 // 20, near(10, 20, 5)])})
        ship = event("ship", "buy", 1, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "1000", "life": {"in": "jumps", "units": "10"}}], "by": [CASH]}, aurora)
        worn = event("worn", "wear", 5, {"units": "5", "into": [{"as": "wear"}]}, {"lot": "ship-1"})
        rest = lambda **more: event("rest", "amend", 3, {"residual": "200"}, {"lot": "ship-1"}, **more)
        for shown in (["receipt-rest"], ["note-1", "note-2"], []):
            self.assertEqual(self.causes([ship, worn], [rest(evidence=shown)]), {"worn/r2": (["rest", *shown[:1]], [100])})
        held = event("held", "open", 0, {"balances": [{"as": "right", "lot": "permit-1", "amount": "60"}]})
        right = lambda name, item, **more: event(name, "begin", 0, {"as": "right"}, {"lot": "permit-1", "item": item, "place": "aurora"}, **more)
        cashed = event("cashed", "sell", 9, {"plant": [{"lot": "permit-1", "amount": "100"}], "by": [CASH]}, {"party": "vega"})
        for shown in (["note-1", "note-2"], []):
            self.assertEqual(self.causes([held, right("told", "berth"), cashed], [right("again", "permit", revision=2, corrects="told", evidence=shown)]), {"cashed/r2": (shown, [40, 40])})
        given = event("own", "gain", 2, {"how": "contributed", "goods": [goods("plate", 10, 8000)]}, {"place": "aurora", "party": "pilot-5"})
        self.assertEqual(self.causes([given], [Friends.gift(self, "back", 6, 4)], **kin), {"own/r2": (behind("back"), [3200, 3200])})
        tea = event("tea", "gain", 1, {"how": "mined", "goods": [goods("tea", 1, None)]}, aurora)
        sold = event("sold", "sell", 5, {"goods": [goods("tea", 1, 100)], "by": [CASH], "charges": [{"as": "fee", "amount": "30"}]}, aurora)
        gift = Friends.gift(self, "gift", 10, 2)
        paid = event("paid", "pay", 4, {"from": [{**CASH, "amount": "10"}], "to": [{"as": "distributed"}]}, {"party": "pilot-5"})
        self.assertEqual(self.causes([Friends.PLATES, tea, gift], [paid, sold], quotes=[quote("plate", 1000, 4, 9)], **kin), {"gift/r2": (behind("sold"), [200, 200])})
        lent = lambda name, time: event(name, "gain", time, {"how": "contributed", "goods": [goods("plate", 4, 3200)]}, {"place": "aurora", "party": "pilot-5"})
        self.assertEqual(self.causes([lent("own", 2), Friends.gift(self, "back", 6, 4)], [lent("first", 1)], **kin), {"own/r2": (behind("back"), [3200, 3200]), "own/r3": (behind("first"), [3200, 3200])})
        lost = event("lost", "lose", 5, {"cause": "raid", "goods": [goods("ore", 4)]}, aurora)
        found = event("found", "gain", 5, {"how": "recovered", "goods": [goods("ore", 2, of="lost")]}, aurora)
        self.assertEqual({name: cause for name, (cause, _) in self.causes([deal("ore", "buy", 2, 10, 100), lost], [found]).items()}, {"lost/r2": behind("found")})
        begun = event("begun", "begin", 1, {"as": "job"}, {"lot": "job-1", "place": "foundry", "purpose": "haul"})
        spent = event("spent", "spend", 2, {"by": [{**CASH, "amount": "50"}], "into": [{"to": "job-1"}]})
        fee = event("fee", "spend", 3, {"by": [{**CASH, "amount": "20"}], "into": [{"as": "fee"}]}, {"lot": "job-1"})
        again = event("again", "begin", 1, {"as": "job"}, {"lot": "job-1", "place": "foundry", "purpose": "water"}, revision=2, corrects="begun")
        self.assertEqual(self.causes([begun, fee], [again])["fee/r2"], (behind("again"), [20]))
        idle = event("idle", "work", 3, {"time": [{"as": "idle", "amount": "5"}]}, {"lot": "job-1", "actor": "pilot-1"})
        self.assertEqual(self.causes([begun, idle], [again])["idle/r2"], (behind("again"), [5]))
        seen = event("seen", "count", 5, {"goods": [goods("hauler", 1, lot="ship-1")]})
        moved = event("moved", "move", 3, {"plant": [{"lot": "ship-1"}], "to": {"place": "borealis"}})
        self.assertEqual(self.causes([ship, seen], [moved])["seen/r2"][0], behind("moved"))
        gone = [begun, spent, event("never", "void", 1, {}, known=50, revision=2, corrects="begun"), {**begun, "id": "anew", "admittedMs": "60"}]
        self.assertEqual({name: cause for name, (cause, _) in self.causes(gone[:2], gone[2:]).items() if name == "spent/r2"}, {"spent/r2": behind("never")})

    def test_a_correction_names_who_said_what_an_unseen_lot_is(self):
        aurora, party = {"place": "aurora"}, {"place": "aurora", "party": "vega"}
        flown = lambda name, lot, item, **more: event(name, "wear", 5, {"units": "5", "into": [{"as": "wear"}]}, {"lot": lot, "item": item}, **more)
        moved = event("m", "move", 3, {"plant": [{"lot": "ship-1"}], "to": {"place": "borealis"}}, aurora)
        named = self.causes([moved, flown("w", "ship-1", "hauler")], [flown("w2", "ship-1", "scout", revision=2, corrects="w")])
        self.assertEqual({name: cause for name, (cause, _) in named.items()}, {"m/r2": ["receipt-w2"], "m/r3": ["receipt-w2"]})
        job = self.causes([Unseen.PAID, Unseen.MADE], [flown("w", "job-1", "hauler")])
        self.assertEqual({name: cause for name, (cause, _) in job.items()}, {"p/r2": ["receipt-w"], "y/r2": ["receipt-w"]})
        ore = lambda name, time, amount: event(name, "buy", time, {"goods": [goods("ore", 10, amount)], "by": [CASH]}, aurora)
        both = event("s", "sell", 9, {"goods": [goods("ore", 5, 500)], "plant": [{"lot": "ship-1", "item": "hauler", "amount": "10000"}], "by": [CASH]}, party)
        again = event("again", "buy", 20, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "8000"}], "by": [CASH]}, {**aurora, "party": "kestrel"})
        self.assertEqual(self.causes([ore("ore", 2, 100), both], [ore("late", 5, 300), again]), {"s/r2": (behind("late"), [50])})

    def test_a_correction_names_eight_events_and_one_without_a_record(self):
        deal = lambda name, kind, time, units, amount, **rest: event(name, kind, time, {"goods": [goods("ore", units, amount)], "by": [CASH]}, {"place": "aurora"}, **rest)
        late = lambda bare: [deal(f"p{n:02}", "buy", 3 + n, 1, 50, evidence=n != bare) for n in range(10)]
        some, rows = [f"p{n:02}" for n in range(8)], [deal("ore", "buy", 2, 10, 100), deal("sale", "sell", 40, 5, 900)]
        self.assertEqual(self.causes(rows, [deal("late", "buy", 3, 10, 500, evidence=["fill-1", "fill-2"])]), {"sale/r2": (["late", "fill-1"], [600 * 5 // 20 - 100 * 5 // 10])})
        said = [{**row, "data": {**row["data"], "basis": "asserted"}} if row["id"] == "p09" else row for row in late(None)]
        for story, names in ((late(None), behind(*some)), (late(9), [*some, "p09"]), (said, [*some, "p09"]), (late(3), some)):
            self.assertEqual(self.causes(rows, story), {"sale/r2": (names, [600 * 5 // 20 - 100 * 5 // 10])})

    def test_an_event_whose_lot_was_taken_back_leaves_the_books_until_it_fits_again(self):
        begin = lambda name, known: event(name, "begin", 1, {"as": "job"}, {"lot": "job-1", "place": "foundry"}, known=known)
        rows = [START, begin("o", 1), event("x", "spend", 2, {"by": [{**CASH, "amount": "50"}], "into": [{"to": "job-1"}]}),
                event("no", "void", 1, {}, known=3, revision=2, corrects="o"), begin("again", 4)]
        entries = self.book(rows)
        self.assertEqual([(entry["id"], entry["corrects"], entry["admittedMs"]) for entry in entries], [
            ("start", None, "0"), ("o", None, "1"), ("x", None, "2"), ("no", "o", "3"), ("x/r2", "x", "3"), ("again", None, "4"), ("x/r3", "x/r2", "4")])
        self.expect([entry for entry in entries if entry["admittedMs"] <= "3"], {"cr equity:opening": -100000, "cr asset:cash treasury": 100000}, "cr", "count")
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99950, "cr asset:wip foundry job-1": 50})
        self.refuse(rows[:-1], "x: job-1 has not begun")

    def test_an_explanation_that_changes_leaves_the_rest_of_the_gap_open(self):
        paid = lambda name, word, **rest: event(name, "earn", 1, {"services": [{"as": word}], "by": [{"as": "gap", "of": "up", "place": "treasury", "amount": "30"}]}, **rest)
        entries = self.book([START, event("up", "gap", 1, {"how": "found", "cash": [{"place": "treasury", "amount": "50"}]}),
                             paid("s", "berth", known=5), paid("s2", "repair", known=6, revision=2, corrects="s")])
        self.assertEqual([entry["id"] for entry in entries], ["start", "up", "s", "s2/r2", "s2"])
        self.assertEqual(sum(size for _, size in open_items(entries).values()), 20)
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 100050, "cr equity:unidentified treasury": -20, "cr revenue:service:repair": -30})

    def test_late_evidence_explains_a_shortage_and_a_count(self):
        rows = [START, event("s", "sell", 5, {"goods": [goods("ore", 5, 900)], "by": [CASH]}, {"place": "aurora"}),
                event("c", "count", 6, {"goods": [goods("ore", 5)], "cash": [{"place": "treasury", "amount": "99900"}]}, {"place": "aurora"}),
                event("late", "buy", 3, {"goods": [goods("ore", 10, 1000)], "by": [CASH]}, {"place": "aurora"}, known=20)]
        before, after = self.book(rows[:3]), self.book(rows)
        self.assertEqual(list(open_items(before).values()), [("missing", 1000)])
        self.assertEqual(balances(before)["item:ore in:found aurora"], -10)
        self.assertEqual(open_items(after), {})
        self.assertNotIn("item:ore in:found aurora", balances(after))
        self.expect(after, {"cr equity:opening": -100000, "cr asset:cash treasury": 99900, "cr asset:stock aurora ore": 500,
                            "cr expense:goods aurora ore": 500, "cr revenue:goods aurora ore": -900, "cr memo:counted treasury": 99900,
                            "cr memo:contra": -99900})

    def test_prior_journal_is_kept_and_extended(self):
        rows = self.late()
        first = self.raw(rows[:3])
        added = self.raw(rows, prior=first)
        self.assertEqual([json.loads(row)["id"] for row in added.splitlines()], ["late", "s/r2"])
        self.assertEqual(first + added, self.raw(rows))
        self.assertEqual(self.raw(rows, prior=first + added), "")

    def test_prior_journal_must_follow_from_the_events(self):
        rows = self.late()
        first = self.raw(rows[:3])
        backdated = rows[:3] + [event("x", "spend", 4, {"by": [{**CASH, "amount": "5"}], "into": [{"as": "fee"}]})]
        for events, prior, word in [(backdated, first, "tells another story at x"), (rows[:2], first, "do not lead to s"),
                                    (rows[:3], first.replace("900", "901"), "tells another story at s"),
                                    (rows[:3], first.replace('"epoch":"s1"', '"epoch":"s0"'), "The prior journal has another scope"),
                                    (rows[:3], first.replace('"entity":"lantern"', '"entity":"kestrel"'), "The prior journal has another scope")]:
            self.refused(self.run_book(events, prior), word)

    def test_revision_of_an_event_restates_it(self):
        spend = {"by": [{**CASH, "amount": "300"}], "into": [{"as": "fuel"}]}
        rows = [START, event("p", "spend", 10, spend, {"purpose": "haul"}),
                event("p-two", "spend", 10, {"by": [{**CASH, "amount": "320"}], "into": [{"as": "fuel"}]}, {"purpose": "haul"}, known=20, revision=2, corrects="p"),
                event("p-three", "spend", 10, {"by": [{**CASH, "amount": "320"}], "into": [{"as": "fuel"}]}, {"purpose": "rescue"}, known=30, revision=3, corrects="p-two"),
                event("p-four", "void", 10, {}, known=40, revision=4, corrects="p-three")]
        entries = self.book(rows[:3])
        self.assertEqual([(m["amount"], m["to"]["account"]) for m in entries[-1]["moves"]], [("20", "expense:fuel")])
        entries = self.book(rows[:4])
        self.assertEqual([(e["id"], e["revision"], e["corrects"], e["at"]) for e in entries[2:]], [
            ("p-two", 2, "p", {"purpose": "haul"}), ("p-three/r3", 3, "p-two", {"purpose": "haul"}), ("p-three", 4, "p-three/r3", {"purpose": "rescue"})])
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99680, "cr expense:fuel rescue": 320})
        entries = self.book(rows)
        self.assertEqual((entries[-1]["id"], entries[-1]["kind"], entries[-1]["at"]), ("p-four", "spend", {"purpose": "rescue"}))
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 100000})

    def test_an_event_waits_for_its_lot_to_be_known(self):
        rows = [START, event("l", "spend", 5, {"by": [{**CASH, "amount": "70"}], "into": [{"to": "job-1"}]}),
                event("o", "begin", 4, {"as": "job"}, {"lot": "job-1", "place": "foundry"}, known=30)]
        entries = self.book(rows)
        self.assertEqual([(e["id"], e["admittedMs"]) for e in entries], [("start", "0"), ("o", "30"), ("l", "30")])
        self.refuse(rows[:2], "l: job-1 has not begun")

    def test_the_same_event_twice_counts_once(self):
        rows = self.late()
        self.assertEqual(self.raw(rows + rows), self.raw(rows))
        other = event("s", "sell", 5, {"goods": [goods("ore", 5, 901)], "by": [CASH]}, {"place": "aurora"})
        self.refuse(rows + [other], "Line 5: s: the same identity tells two stories")


class Refused(Case):
    def refuses(self, table, before=(), **policy):
        for name, (row, *words) in table.items():
            with self.subTest(mistake=name):
                rows = row if isinstance(row, list) else [row]
                self.refuse([START, *before, *rows], rows[-1]["id"], *words, **policy)

    def spend(self, by=None, into=None, at=None, **rest):
        return event("x", "spend", 5, {"by": [by or {**CASH, "amount": "9"}], "into": [into or {"as": "fee"}]}, at, **rest)

    def test_words_the_language_does_not_have(self):
        ore = goods("ore", 1, 5)
        self.refuses({
            "kind": (event("x", "teleport", 5, {}), "Unknown kind of event teleport"),
            "field": (event("x", "use", 5, {"goods": [goods("ore", 1)], "colour": "red"}), "colour"),
            "missing field": (event("x", "gain", 5, {"goods": [ore]}), "how"),
            "line field": (self.spend({**CASH, "amount": "9", "colour": "red"}), "by: ", "colour"),
            "money word": (self.spend({"as": "wallet", "amount": "9"}), "by: Unknown word wallet"),
            "cost word": (self.spend(into={"as": "fun"}), "into: Unknown word fun"),
            "shell": (event("x", "begin", 5, {"as": "raft"}, {"lot": "raft-1"}), "Nothing can begin as raft"),
            "gain": (event("x", "gain", 5, {"how": "wished", "goods": [ore]}), "Nothing is gained as wished"),
            "gap": (event("x", "gap", 5, {"how": "odd", "cash": [{"place": "treasury", "amount": "9"}]}), "A gap is found or missing"),
            "activity": (event("x", "work", 5, {"time": [{"as": "daydream", "amount": "9"}]}, {"actor": "pilot-1"}), "Unknown activity of a pilot"),
            "basis": (event("x", "spend", 5, {"by": [{**CASH, "amount": "9"}], "into": [{"as": "fee"}], "basis": "unexplained"}),
                      "Only the books can call something unexplained"),
            **{f"{basis} without a record": (event("x", "spend", 5, {"by": [{**CASH, "amount": "9"}], "into": [{"as": "fee"}], "basis": basis}, evidence=False), "Without a record this is only asserted")
               for basis in ("observed", "agreed")},
            "a move observed without a record": (event("x", "post", 5, {"moves": [{"unit": "cr", "amount": "1", "from": {"account": "asset:cash", "place": "treasury"}, "to": {"account": "expense:fee"}, "basis": "observed"}]}, evidence=False),
                                                 "Without a record this is only asserted"),
            "account": (event("x", "post", 5, {"moves": [{"unit": "cr", "amount": "1", "from": {"account": "asset:gold"},
                                                          "to": {"account": "asset:cash"}}]}), "outside the standard chart")})

    def test_the_mistake_is_named_and_not_what_follows_from_it(self):
        at, inside = {"place": "aurora"}, {"lot": "crate-1"}
        own = event("own", "open", 0, {"goods": [goods("ore", 10, 1000)]}, at)
        raid = lambda name, time, known, of=at: event(name, "lose", time, {"cause": "raid", "goods": [goods("ore", 4)], "from": of}, of, known=known, evidence=False)
        home = lambda time: event("a", "gain", time, {"how": "recovered", "goods": [goods("ore", 4, of="z")]}, at)
        sent = event("p", "begin", 1, {"as": "parcel", "goods": [goods("ore", 4)], "from": at}, {**inside, **at})
        for name, pools, *rows in (
                ("the cause is older and came late", "place", raid("z", 2, 9), home(5)),
                ("both in one moment", "place", raid("z", 5, 9), home(5)),
                ("both in one moment, and in one pool", "entity", raid("z", 5, 9), home(5)),
                ("a parcel ends in the moment in which it is robbed", "place", sent, event("a", "close", 5, {}, inside), raid("z", 5, 9, inside)),
                ("a parcel ends well in the moment in which it is robbed", "place", sent, event("a", "close", 5, {"to": at}, inside), raid("z", 5, 9, inside)),
                ("a ship is looked for in the moment in which it is robbed", "place", event("s", "open", 0, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "8000"}]}, at),
                 event("a", "count", 5, {"goods": [goods("hauler", 2, lot="ship-1")]}, at), raid("z", 5, 9)),
                ("two that have nothing to do with each other", "place", raid("z", 5, 5), raid("a", 5, 9)),
                ("the same, and the older one came late", "place", raid("z", 2, 9), raid("a", 5, 5))):
            with self.subTest(case=name):
                self.refuse([START, own, *rows], "GAIAP: z: Only a record shows a loss.", pools=pools)

    def test_amounts_that_cannot_be(self):
        sale = {"goods": [goods("ore", 2, 9)], "by": [{**CASH, "amount": "10"}]}
        self.refuses({
            "null money": (self.spend({**CASH, "amount": None}), "Money needs a known positive amount"),
            "zero money": (self.spend({**CASH, "amount": "0"}), "Money needs a known positive amount"),
            "number": (self.spend({**CASH, "amount": 9}), "by: "),
            "fraction": (self.spend({**CASH, "amount": "9.5"}), "Expected a decimal string"),
            "negative": (self.spend({**CASH, "amount": "-9"}), "Expected a decimal string"),
            "leading zero": (self.spend({**CASH, "amount": "09"}), "Noncanonical decimal string"),
            "zero units": (event("x", "buy", 5, {"goods": [goods("ore", 0, 5)], "by": [CASH]}), "Goods need at least one unit"),
            "null units": (event("x", "buy", 5, {"goods": [goods("ore", None, 5)], "by": [CASH]}), "Goods need at least one unit"),
            "sums": (event("x", "sell", 5, sale, {"place": "aurora"}), "The lines add up to 9, not to 10"),
            "total": (event("x", "sell", 5, {**sale, "total": "11"}, {"place": "aurora"}), "The lines add up to 9, not to 11"),
            "zero total": (event("x", "buy", 5, {"goods": [goods("ore", 2)], "total": "0", "by": [CASH]}, {"place": "aurora"}), "A total is a positive amount"),
            "silent": (event("x", "spend", 5, {"by": [CASH], "into": [{"as": "fee"}]}), "Neither side says how much"),
            "two silent": (event("x", "spend", 5, {"by": [{**CASH, "amount": "9"}], "into": [{"as": "fee"}, {"as": "fuel"}]}), "need weights"),
            "zero weights": (self.spend(into={"as": "fee", "weight": "0"}), "The weights add up to zero"),
            "change": (event("x", "spend", 5, {"by": [{**CASH, "amount": "9"}], "back": [{**CASH, "amount": "9"}], "into": [{"as": "fee"}]}),
                       "More comes back than was paid"),
            "measure": (event("x", "achieve", 5, {"results": [{"metric": "guests", "amount": "0"}]}), "A measure needs a positive amount"),
            "due": (self.spend({"as": "payable", "lot": "bill-1", "amount": "9", "dueMs": "0"}), "A due time is after zero"),
            "due without a lot": (self.spend({"as": "payable", "amount": "9", "dueMs": "50"}), "A claim with a due time needs a lot"),
            "nothing builds up": (self.spend({"as": "payable", "lot": "bill-1", "amount": "9", "dueMs": "50", "evenly": "0"}), "What builds up evenly is above zero"),
            "builds up without a lot": (self.spend({"as": "payable", "amount": "9", "evenly": "5"}), "What builds up evenly needs a lot"),
            "empty list": (event("x", "use", 5, {"goods": []}), "goods: an empty list says nothing"),
            "nothing": (event("x", "move", 5, {}), "The event says nothing")})

    def test_costs_only_the_books_can_know(self):
        at = {"place": "quarry"}
        self.refuses({
            "mined with a price": (event("x", "gain", 5, {"how": "mined", "goods": [goods("ore", 2, 9)]}, at), "only from the run that spent it"),
            "gift with a price": (event("x", "gain", 5, {"how": "given", "goods": [goods("ore", 2, 9)]}, at), "A gift has no cost. Write null"),
            "contribution without a word on price": (event("x", "gain", 5, {"how": "contributed", "goods": [goods("ore", 2)]}, at),
                                                     "Write null when it is not known"),
            "opening without a word on price": (event("x", "open", 5, {"goods": [goods("ore", 2)]}, at), "Write null when it is not known"),
            "gap with a price": (event("x", "gap", 5, {"how": "found", "goods": [goods("ore", 2, 9)]}, at), "nobody can explain have no known cost"),
            "used at a price": (event("x", "use", 5, {"goods": [goods("ore", 2, 9)], "into": [{"as": "fuel"}]}, at), "The books work out this cost"),
            "moved at a price": (event("x", "move", 5, {"goods": [goods("ore", 2, 9)], "to": {"place": "aurora"}}, at), "The books work out this cost"),
            "sold at no price": (event("x", "sell", 5, {"goods": [goods("ore", 2, None)], "by": [{**CASH, "amount": "9"}]}, at), "needs a known amount"),
            "shared by amounts": (event("x", "use", 5, {"goods": [goods("ore", 2)], "into": [{"as": "fuel", "amount": "9"}]}, at), "shared by weights")})

    def test_clocks_and_scope(self):
        other = {**self.spend(), "entity": "vega"}
        old = {**self.spend(), "format": "gaiap-event/9"}
        self.refuses({
            "seen before it happened": (self.spend(seen=4, known=9), "Impossible clocks"),
            "known before it was seen": (self.spend(seen=9, known=8), "Impossible clocks"),
            "reserved identity": ({**self.spend(), "id": "x/r2"}, "cannot end like a generated correction"),
            "a count without a time": (event("x", "count", None, {"cash": [{"place": "treasury", "amount": "5"}]}, known=5), "A count event needs the time it happened"),
            "a beginning without a time": (event("x", "begin", None, {"as": "job"}, {"lot": "job-1"}, known=5), "A begin event needs the time it happened"),
            "an explanation without a time": (event("x", "earn", None, {"services": [{"as": "berth"}], "by": [{"as": "gap", "of": "start", "place": "treasury", "amount": "5"}]}, known=5),
                                              "An event without a time explains nothing"),
            "about nothing that is there": (event("x", "spend", None, {"by": [{**CASH, "amount": "5"}], "into": [{"to": "job-9"}]}, known=5), "x: job-9 has not begun"),
            "other entity": (other, "Mixed scope"),
            "other version": (old, "Unknown event version")})
        self.refuse("", "No events")
        self.refuse("salt", "Line 1: ")
        self.refuse(json.dumps({**START, "entity": "lan tern"}), "Line 1: ")
        self.refused(subprocess.run([BINARY, "book"], text=True, capture_output=True), "Usage: gaiap book")
        self.refuse([START], "The policy is for another entity", entity="vega")
        self.refuse([event("x", "void", 5, {}, revision=1)], "x: ", "names it in corrects")

    def test_names_the_policy_does_not_know(self):
        policy = {"places": [{"id": "treasury", "parent": None, "kind": "account"}],
                  "purposes": [{"id": "haul", "parent": None, "title": "Haul", "level": "order", "aim": "move", "goals": [], "revisions": []}],
                  "parties": [{"id": "pilot-1", "kind": "member"}]}
        self.refuses({
            "place": (self.spend(at={"place": "place-9"}), "Place place-9 is not in the policy"),
            "place of a line": (self.spend({"as": "cash", "place": "place-9", "amount": "9"}), "Place place-9 is not in the policy"),
            "purpose": (self.spend(into={"as": "fee", "purpose": "fun"}), "Purpose fun is not in the policy"),
            "own pilot": (event("x", "sell", 5, {"goods": [goods("ore", 1, 9)], "by": [CASH]}, {"place": "treasury", "party": "pilot-1"}),
                          "pilot-1 belongs to the same books"),
            "own pilot who pays": (event("x", "earn", 5, {"services": [{"as": "fare"}], "by": [{**CASH, "party": "pilot-1", "amount": "9"}]}),
                                   "pilot-1 belongs to the same books")}, **policy)

    def test_money_that_moves_the_wrong_way(self):
        cash, debt = {**CASH, "amount": "9"}, {"as": "payable", "lot": "bill-1", "amount": "9"}
        self.refuses({
            "pay without cash": (event("x", "pay", 5, {"from": [debt], "to": [{"as": "advance", "lot": "a-1"}]}), "A payment takes cash"),
            "pay into cash": (event("x", "pay", 5, {"from": [cash], "to": [{"as": "cash", "place": "aurora"}]}), "A payment takes cash"),
            "collect from cash": (event("x", "collect", 5, {"from": [cash], "to": [{"as": "cash", "place": "aurora"}]}), "A collection brings cash in"),
            "apply cash": (event("x", "apply", 5, {"from": [cash], "to": [debt]}), "Use pay or collect when cash moves"),
            "cash without a place": (self.spend({"as": "cash", "amount": "9"}), "Cash needs a place"),
            "goods without a place": (event("x", "use", 5, {"goods": [goods("ore", 1)], "into": [{"as": "fuel"}]}), "Goods need a place"),
            "bought goods without a place": (event("x", "buy", 5, {"goods": [goods("ore", 1, 5)], "by": [CASH]}), "Goods need a place"),
            "moved from nowhere": (event("x", "move", 5, {"goods": [goods("ore", 1)], "to": {"place": "aurora"}}), "Goods need a place"),
            "counted nowhere": (event("x", "count", 5, {"goods": [goods("ore", 1)]}), "Goods need a place"),
            "found nowhere": (event("x", "gap", 5, {"how": "found", "goods": [goods("ore", 1)]}), "Goods need a place"),
            "opened nowhere": (event("x", "open", 0, {"goods": [goods("ore", 1, 5)]}), "Goods need a place"),
            "escrow without a lot": (self.spend({"as": "escrow", "amount": "9"}), "Escrow needs the lot it belongs to"),
            "allowance never made": ([event("l", "pay", 1, {"from": [cash], "to": [{"as": "lent", "lot": "n-1"}]}),
                                      event("x", "apply", 5, {"from": [{"as": "lent", "lot": "n-1"}], "to": [{"as": "allowance", "lot": "n-1", "amount": "9"}]})],
                                     "The allowance holds only 0"),
            "impaired twice over": ([event("l", "pay", 1, {"from": [cash], "to": [{"as": "lent", "lot": "n-1"}]}),
                                     event("x", "impair", 5, {"claims": [{"as": "lent", "lot": "n-1", "amount": "10"}]})], "Only 9 is left to impair"),
            "impaired debt": (event("x", "impair", 5, {"claims": [debt]}), "Only a claim can be impaired this way"),
            "opened a result": (event("x", "open", 5, {"balances": [{"as": "grant", "amount": "9"}]}), "Only money, claims and debts open")})

    def test_lots_used_against_their_nature(self):
        ore = event("b", "buy", 1, {"goods": [goods("ore", 9, 90)], "by": [CASH]}, {"place": "foundry"})
        job = event("j", "begin", 2, {"as": "job", "goods": [goods("ore", 5)], "from": {"place": "foundry"}}, {"lot": "job-1", "place": "foundry"})
        bid = event("q", "begin", 2, {"as": "bid", "cash": [{"place": "treasury", "amount": "50"}]}, {"lot": "bid-1"})
        run = event("r", "begin", 2, {"as": "run"}, {"lot": "run-1"})
        guest = event("g", "begin", 2, {"as": "custody", "goods": [goods("glass", 5)]}, {"lot": "crate-1", "place": "aurora", "party": "vega"})
        feed = event("f", "spend", 3, {"by": [{**CASH, "amount": "9"}]}, {"lot": "job-1"})
        shut = event("c", "close", 3, {"to": {"place": "foundry"}}, {"lot": "job-1"})
        at = {"lot": "job-1"}
        plates, hull = {"goods": [goods("plate", 1)]}, {"lot": "ship-1", "item": "hauler"}
        self.refuses({
            "no lot": (event("x", "yield", 5, {**plates, "final": True}, {"place": "foundry"}), "A yield event names its lot in at"),
            "never begun": (event("x", "close", 5, {"to": {"place": "foundry"}}, {"lot": "job-9"}), "job-9 has not begun"),
            "never begun, and nobody says where": (event("x", "yield", 5, {**plates, "final": True}, {"lot": "job-9"}), "Goods need a place"),
            "begun twice": (event("x", "begin", 5, {"as": "run"}, at), "job-1 has begun already"),
            "closed": ([shut, event("x", "spend", 5, {"by": [{**CASH, "amount": "9"}]}, at)], "job-1 is closed"),
            "final and left": (event("x", "yield", 5, {**plates, "final": True, "left": "2"}, at), "Say either final or how much is left"),
            "neither final nor left": (event("x", "yield", 5, plates, at), "Say either final or how much is left"),
            "nothing left": (event("x", "yield", 5, {**plates, "left": "0"}, at), "Nothing left to come means final"),
            "a weight for goods": (event("x", "yield", 5, {"goods": [goods("plate", 1, weight="4"), goods("slag", 1)], "final": True}, at),
                                   "goods: Goods share by price or by units. Leave the weight out"),
            "one weight": (event("x", "yield", 5, {"plant": [{**hull, "weight": "4"}, {**hull, "lot": "ship-2"}], "left": "2"}, at), "Lines without an amount need weights"),
            "one weight and nothing left": (event("x", "yield", 5, {"plant": [{**hull, "weight": "4"}, {**hull, "lot": "ship-2"}], "final": True}, at), "Lines without an amount need weights"),
            "a ship without weight": (event("x", "yield", 5, {**plates, "plant": [hull], "final": True}, at), "Lines without an amount need weights"),
            "goods and a ship with more to come": (event("x", "yield", 5, {**plates, "plant": [{**hull, "weight": "4"}], "left": "2"}, at),
                                                   "While more is to come, goods and other things need events of their own"),
            "final with goods inside": (event("x", "yield", 5, {**plates, "final": True}, at), "job-1 still holds 5 of item:ore"),
            "outcome": (event("x", "yield", 5, {"how": "wished", **plates, "left": "2"}, at), "Goods cannot be wished"),
            "vague source": (event("x", "use", 5, {"goods": [goods("ore", 1)], "into": [{"as": "fuel"}]}, at), "Say in from whether the ore comes out of job-1"),
            "close with goods inside": (event("x", "close", 5, {}, at), "Say in to where the ore goes"),
            "close with cost inside": ([feed, event("x", "close", 5, {"to": {"place": "foundry"}}, at)], "job-1 has collected cost"),
            "close with escrow inside": (event("x", "close", 5, {}, {"lot": "bid-1"}), "Say in cash where the escrow returns to"),
            "run lands nowhere": (event("x", "yield", 5, {"goods": [goods("ore", 1)], "final": True}, {"lot": "run-1"}), "Say in to where the goods land"),
            "bid makes nothing": (event("x", "yield", 5, {**plates, "final": True}, {"lot": "bid-1"}), "bid-1 makes nothing"),
            "bid takes no cost": (event("x", "spend", 5, {"by": [{**CASH, "amount": "9"}]}, {"lot": "bid-1"}), "Say in into what this was for"),
            "bid takes no cost by name": (self.spend(into={"to": "bid-1"}), "bid-1 collects no cost"),
            "guest goods sold": (event("x", "sell", 5, {"goods": [goods("glass", 1, 9)], "from": {"lot": "crate-1"}, "by": [CASH]}), "Goods of others are not yours to use"),
            "guest goods made": (event("x", "buy", 5, {"goods": [goods("glass", 1, 9)], "to": {"lot": "crate-1"}, "by": [CASH]}), "Goods of others cannot become your own"),
            "guest goods overdrawn": (event("x", "move", 5, {"goods": [goods("glass", 6)], "from": {"lot": "crate-1"}, "to": {"place": "aurora"}}), "Nobody entrusted that many"),
            "same place": (event("x", "move", 5, {"goods": [goods("ore", 1)], "from": {"place": "foundry"}, "to": {"place": "foundry"}}), "two different holdings"),
            "same till": (event("x", "move", 5, {"cash": [{"place": "treasury", "amount": "9"}], "from": {"lot": "job-1"}, "to": {"place": "treasury"}}), "two different holdings"),
            "money set aside somewhere else": (event("x", "begin", 5, {"as": "bid", "cash": [{"place": "treasury", "amount": "9", "to": {"place": "aurora"}}]}, {"lot": "bid-2"}), "cash: Unexpected field to"),
            "several uses": (event("x", "use", 5, {"goods": [goods("ore", 1)], "into": [{"as": "fuel"}, {"as": "aid"}]}, {"place": "foundry"}), "several uses need weights"),
            "no stock to carry it": (self.spend(into={"as": "stock", "item": "gas", "place": "foundry"}), "No gas is left there to carry this cost"),
            "a trip that promises goods": (event("x", "begin", 5, {"as": "run", "makes": [goods("ore", 9)]}, {"lot": "run-2"}), "Only a job or a building site says what it makes"),
            "a trip that promises goods later": (event("x", "amend", 5, {"makes": [goods("ore", 9)]}, {"lot": "run-1"}), "Only a job or a building site says what it makes"),
            "goods to come that cost something": (event("x", "amend", 5, {"makes": [goods("plate", 1, 9)]}, at), "makes: Unexpected field amount"),
            "goods to come without a number": (event("x", "amend", 5, {"makes": [goods("plate", None)]}, at), "Goods need at least one unit"),
            "no goods to come": (event("x", "amend", 5, {"makes": [goods("plate", 0)]}, at), "Goods need at least one unit"),
            "a ship nobody has": (event("x", "begin", 5, {"as": "run", "with": "ship-9"}, {"lot": "run-2"}), "ship-9 is no ship or machine of these books"),
            "a job as a ship": (event("x", "begin", 5, {"as": "run", "with": "job-1"}, {"lot": "run-2"}), "job-1 is no ship or machine of these books"),
            "an order with a ship": (event("x", "begin", 5, {"as": "bid", "with": "job-1"}, {"lot": "bid-2"}), "Only a job, a trip or a building site has a ship or a machine"),
            "a ship named later": (event("x", "amend", 5, {"with": "ship-1", "committed": "1"}, at), "Unexpected field with"),
            "a trip by a recipe": (event("x", "begin", 5, {"as": "run", "recipe": "plate-2", "makes": [goods("plate", 1)]}, {"lot": "run-2"}), "Only a job or a building site says what it makes"),
            "a recipe for nothing": (event("x", "begin", 5, {"as": "job", "recipe": "plate-2"}, {"lot": "job-2", "place": "foundry"}), "Say in makes what this recipe gives")},
            [ore, job, bid, run, guest])

    def test_terms_of_claims_and_debts_that_are_not_there(self):
        owed = lambda name, lot, party: event(name, "collect", 1, {"from": [{"as": "borrowed", "lot": lot}], "to": [{**CASH, "amount": "90"}]}, {"party": party})
        lent = lambda name, lot, party: event(name, "pay", 1, {"from": [{**CASH, "amount": "40"}], "to": [{"as": "lent", "lot": lot}]}, {"party": party})
        terms = lambda lot, data, **at: event("x", "amend", 5, data, {"lot": lot, **at})
        self.refuses({
            "a due time for nothing": (terms("loan-9", {"dueMs": "9"}), "loan-9 is no open claim or debt"),
            "a due time with somebody else": (terms("loan-1", {"dueMs": "9"}, party="vega"), "loan-1 is no open claim or debt"),
            "interest of nothing": (terms("loan-9", {"evenly": "9"}), "loan-9 is no open claim or debt"),
            "interest without an end": (terms("loan-1", {"evenly": "9"}), "loan-1 builds up evenly until when? Say it in dueMs"),
            "interest without an end from the start": (event("x", "pay", 5, {"from": [{**CASH, "amount": "40"}], "to": [{"as": "lent", "lot": "note-2", "evenly": "9"}]}), "note-2 builds up evenly until when? Say it in dueMs"),
            "interest whose end is taken away": (terms("note-3", {"dueMs": "0"}), "note-3 builds up evenly until when? Say it in dueMs"),
            "interest after its end": (terms("loan-1", {"evenly": "9", "dueMs": "5"}), "loan-1 falls due at 5. Nothing builds up after that"),
            "interest twice in one lot": (event("x", "pay", 5, {"from": [{**CASH, "amount": "40"}], "to": [{"as": "lent", "lot": "note-3", "dueMs": "90", "evenly": "9"}]}, {"party": "vega"}),
                                          "note-3 builds up evenly already. Give this part a lot of its own, or change the terms with amend"),
            "interest until two ends": (event("x", "pay", 5, {"from": [{**CASH, "amount": "40"}], "to": [{"as": "lent", "lot": "note-3", "dueMs": "80"}]}, {"party": "kestrel"}),
                                        "note-3 builds up evenly and falls due with two parties. Give each a lot of its own"),
            "interest of a ship": (terms("ship-1", {"evenly": "9", "dueMs": "90"}), "An asset has a life. Only a claim, a debt or a promise builds up evenly"),
            "a pledge for nothing": (terms("loan-9", {"pledged": ["ship-1"]}), "loan-9 is no open claim or debt"),
            "a pledge for a promise that owes nothing": (terms("deal-1", {"pledged": ["ship-1"]}), "deal-1 is no open claim or debt"),
            "a pledge for one of two": (terms("loan-2", {"pledged": ["ship-1"]}), "loan-2 is open with several parties. Say in party with whom"),
            "a pledge for both sides": (terms("swap-1", {"pledged": ["ship-1"]}), "swap-1 is both a claim and a debt"),
            "a pledge that nobody has": (terms("loan-1", {"pledged": ["ship-9"]}), "ship-9 is no lot of these books"),
            "an own ship pledged by others": (terms("note-1", {"pledged": ["ship-1"]}), "ship-1 is yours. Nobody can pledge it to you"),
            "a thing pledged twice at once": (terms("loan-1", {"pledged": ["ship-1", "ship-1"]}), "pledged: ship-1 is named twice"),
            "a pledge that is no name": (terms("loan-1", {"pledged": ["ship 1"]}), "Invalid public identifier")},
            [owed("a", "loan-1", "bank"), owed("b", "loan-2", "bank"), owed("c", "loan-2", "vega"), lent("d", "note-1", "vega"), owed("e", "swap-1", "vega"), lent("f", "swap-1", "vega"),
             event("g", "begin", 1, {"as": "contract"}, {"lot": "deal-1", "party": "vega"}),
             event("i", "pay", 1, {"from": [{**CASH, "amount": "40"}], "to": [{"as": "lent", "lot": "note-3", "dueMs": "90", "evenly": "6"}]}, {"party": "vega"}),
             event("h", "buy", 1, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "80"}], "by": [CASH]}, {"place": "aurora"})])

    def test_names_as_long_as_an_account_can_be(self):
        ship = event("s", "buy", 1, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "80"}], "by": [CASH]}, {"place": "aurora"})
        loan = lambda name: event("l", "collect", 1, {"from": [{"as": "borrowed", "lot": name}], "to": [{**CASH, "amount": "9"}]}, {"party": "bank"})
        worlds = {
            "a service": (176, lambda name: [event("x", "earn", 5, {"services": [{"as": name, "amount": "5"}], "by": [CASH]})]),
            "a kind of fee": (180, lambda name: [event("x", "spend", 5, {"by": [{**CASH, "amount": "5"}], "into": [{"as": f"fee:{name}"}]})]),
            "a kind of life": (187, lambda name: [event("x", "buy", 5, {"plant": [{"lot": "pump-1", "item": "pump", "amount": "5", "life": {"in": name, "units": "5"}}], "by": [CASH]}, {"place": "aurora"})]),
            "a recipe": (174, lambda name: [event("x", "begin", 5, {"as": "job", "recipe": name, "makes": [goods("plate", 1)]}, {"lot": "job-1", "place": "foundry"})]),
            "a loan with a pledge": (172, lambda name: [ship, loan(name), event("x", "amend", 5, {"pledged": ["ship-1"]}, {"lot": name})])}
        self.refuses({what: (world("n" * (most + 1)), "too long for the name of an account") for what, (most, world) in worlds.items()})
        for what, (most, world) in worlds.items():
            with self.subTest(fits=what):
                self.assertEqual(self.book([START, *world("n" * most)])[-1]["id"], "x")

    def test_finished_work_gets_another_purpose(self):
        spent = event("s", "spend", 1, {"by": [{**CASH, "amount": "900"}], "into": [{"as": "fuel"}]}, {"purpose": "haul"})
        end = lambda purpose, account="expense:fuel": {"account": account, **({"purpose": purpose} if purpose else {})}
        move = lambda start, stop, at=None, **rest: event("x", "post", 5, {"moves": [{"unit": "cr", "amount": "300", "from": start, "to": stop}]}, at, **rest)
        why = "Name in evidence who gave this work another purpose"
        self.refuses({
            "another purpose without a decision": (move(end("haul"), end("water"), evidence=False), why),
            "a purpose at last, without a decision": (move(end(None), end("water"), evidence=False), why),
            "the purpose of the whole event": (move(end("haul"), end(None), {"purpose": "water"}, evidence=False), why)}, [spent])
        for row in (move(end("haul"), end("water")), move(end("haul"), end("haul", "expense:supplies"), evidence=False), move(end("haul"), {**end("haul"), "place": "aurora"}, evidence=False)):
            self.assertEqual(len(self.book([START, spent, row])), 3)

    def test_what_a_gift_is_depends_on_who_gives_and_who_gets(self):
        kinds = {"lantern": "self", "pilot-1": "member", "pilot-5": "related", "vega": "independent", "league": "autonomous", "empire": "authority"}
        known = {"parties": [{"id": name, "kind": kind} for name, kind in kinds.items()]}
        comes = lambda word: lambda **at: event("x", "collect", 5, {"from": [{"as": word}], "to": [{**CASH, "amount": "9"}]}, at)
        goes = lambda word: lambda **at: event("x", "spend", 5, {"by": [{**CASH, "amount": "9"}], "into": [{"as": word}]}, at)
        paid = lambda **at: event("x", "pay", 5, {"from": [CASH], "to": [{"as": "distributed", "amount": "9"}]}, at)
        bonus = lambda **at: event("x", "earn", 5, {"services": [{"as": "freight", "amount": "8"}, {"as": "support:bonus", "amount": "1", **at}], "by": [CASH]}, {"party": "vega"})
        charged = lambda word: lambda **at: event("x", "earn", 5, {"services": [{"as": "freight", "amount": "9"}], "charges": [{"as": word, "amount": "2", **at}], "by": [CASH]}, {"party": "guest-1"})
        goods_come = lambda **at: event("x", "gain", 5, {"how": "contributed", "goods": [goods("ore", 1, 9)]}, {"place": "aurora", **at})
        goods_go = lambda **at: event("x", "use", 5, {"goods": [goods("ore", 1)], "into": [{"as": "aid", **at}]}, {"place": "aurora"})
        free = lambda start, stop: lambda **at: event("x", "post", 5, {"moves": [{"unit": "cr", "amount": "9", "from": {"account": start, "place": "treasury"}, "to": {"account": stop, "place": "treasury"}}]}, at)
        spares = lambda **at: event("x", "apply", 5, {"from": [{"as": "gain"}], "to": [{"as": "borrowed", "lot": "loan-1", "amount": "9"}]}, at)
        circle, outside = ("lantern", "pilot-1", "pilot-5"), ("vega", "league", "empire")
        ore = [event("o", "buy", 1, {"goods": [goods("ore", 5, 50)], "by": [CASH]}, {"place": "aurora"})]
        given, taken = "What it gives is", "What it gets is"
        ways = {
            "support": (comes("support"), circle, f"belongs to your own circle. {given} a contribution"), "a bonus": (bonus, circle, f"belongs to your own circle. {given} a contribution"),
            "support written freely": (free("revenue:support", "asset:cash"), circle, f"belongs to your own circle. {given} a contribution"),
            "a grant": (comes("grant"), circle, f"belongs to your own circle. {given} a contribution"),
            "aid": (goes("aid"), circle, f"belongs to your own circle. {taken} a distribution"), "goods as aid": (goods_go, circle, f"belongs to your own circle. {taken} a distribution"),
            "aid as a charge": (charged("aid"), circle, f"belongs to your own circle. {taken} a distribution"),
            "a contribution": (comes("contributed"), outside, f"stands outside your own circle. {given} support or a gift"),
            "goods as a contribution": (goods_come, outside, f"stands outside your own circle. {given} support or a gift"),
            "a distribution": (paid, outside, f"stands outside your own circle. {taken} aid"), "a cost as a distribution": (goes("distributed"), outside, f"stands outside your own circle. {taken} aid"),
            "a distribution written freely": (free("asset:cash", "equity:distributed"), outside, f"stands outside your own circle. {taken} aid"),
            "a forgiven debt": (spares, circle, f"belongs to your own circle. {given} a contribution"),
            "a debt forgiven freely": (free("revenue:gain", "liability:payable"), circle, f"belongs to your own circle. {given} a contribution")}
        for what, (row, wrong, why) in ways.items():
            self.refuses({f"{what}, {party}": (row(party=party), f"{party} {why}") for party in wrong}, ore, **known)
            for party in {*kinds} - {*wrong}:
                with self.subTest(right=what, party=party):
                    self.assertEqual(len(self.book([START, *ore, row(party=party)], **known)), 3)
        nobody = {"support": "Nobody knows who gives this. What an unknown party gives is a contribution", "a bonus": "Nobody knows who gives this",
                  "a forgiven debt": "Nobody knows who gives this. What an unknown party gives is a contribution", "a debt forgiven freely": "Nobody knows who gives this",
                  "a distribution": "Nobody knows who gets this distribution. What an unknown party gets is aid", "a cost as a distribution": "Nobody knows who gets this distribution"}
        for what, (row, *_) in ways.items():
            loose = {"a stranger": row(party="stranger"), "unknown": row(party="unknown"), "nobody": row() if what != "a bonus" else row(party="unknown")}
            why = next((text for name, text in nobody.items() if what.startswith(name)), None)
            if why:
                self.refuses({f"{what}, {who}": (event_, why) for who, event_ in loose.items()}, ore, **known)
                self.refuses({f"{what}, {who}": (loose[who], why) for who in ("unknown", "nobody")}, ore)
                self.assertEqual(len(self.book([START, *ore, loose["a stranger"]])), 3)
            else:
                for who, event_ in loose.items():
                    with self.subTest(right=what, party=who):
                        self.assertEqual(len(self.book([START, *ore, event_], **known)), 3)

    def test_a_claim_is_given_up_as_a_cost(self):
        ties = {"parties": [{"id": "pilot-5", "kind": "related"}, {"id": "vega", "kind": "independent"}]}
        owed = lambda party: event("s", "earn", 1, {"services": [{"as": "berth"}], "by": [{"as": "receivable", "lot": "bill-1", "amount": "90"}]}, {"party": party} if party else {})
        apply = lambda party: event("x", "apply", 5, {"from": [{"as": "receivable", "lot": "bill-1", "amount": "90"}], "to": [{"as": "distributed"}]}, {"party": party})
        spend = lambda into, party=None: event("x", "spend", 5, {"by": [{"as": "receivable", "lot": "bill-1", "amount": "90"}], "into": [{"as": into}]}, {"party": party} if party else {})
        free = event("x", "post", 5, {"moves": [{"unit": "cr", "amount": "90", "from": {"account": "asset:receivable", "lot": "bill-1"}, "to": {"account": "equity:distributed"}}]}, {"party": "pilot-5"})
        why = "owes is a cost. Use spend into credit"
        self.refuses({
            "as a gift to a friend": ([owed("pilot-5"), apply("pilot-5")], f"Giving up what pilot-5 {why}"), "as a cost that is a gift": ([owed("pilot-5"), spend("distributed", "pilot-5")], f"Giving up what pilot-5 {why}"),
            "written freely": ([owed("pilot-5"), free], f"Giving up what pilot-5 {why}"), "as aid": ([owed("vega"), spend("aid", "vega")], f"Giving up what vega {why}"),
            "as aid to nobody": ([owed(None), spend("aid")], f"Giving up what somebody {why}")}, **ties)
        self.expect(self.book([START, owed("pilot-5"), spend("credit", "pilot-5")], **ties), {
            "cr equity:opening": -100000, "cr asset:cash treasury": 100000, "cr revenue:service:berth pilot-5": -90, "cr expense:credit pilot-5": 90})
        note = event("x", "apply", 5, {"from": [{"as": "receivable", "lot": "bill-1", "party": "vega", "amount": "90"}], "to": [{"as": "distributed", "party": "pilot-5"}]})
        entries = self.book([START, owed("vega"), note], **ties)
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 100000, "cr revenue:service:berth vega": -90, "cr equity:distributed pilot-5": 90})
        self.assertEqual([move["basis"] for move in entries[-1]["moves"]], ["allocated"])

    def test_a_lot_says_who_gives(self):
        rules = {"parties": [{"id": "vega", "kind": "independent"}, {"id": "pilot-5", "kind": "related"}]}
        deal = lambda party: event("d", "begin", 1, {"as": "contract"}, {"lot": "deal-1", "party": party})
        help = event("x", "collect", 5, {"from": [{"as": "support"}], "to": [{**CASH, "amount": "9"}]}, {"lot": "deal-1"})
        self.expect(self.book([START, deal("vega"), help], **rules), {"cr equity:opening": -100000, "cr asset:cash treasury": 100009, "cr revenue:support deal-1 vega": -9})
        self.refuses({"a friend's promise": ([deal("pilot-5"), help], "pilot-5 belongs to your own circle")}, **rules)

    def test_a_tie_counts_from_the_day_the_policy_says_so(self):
        ties = lambda kind: {"parties": [{"id": "pilot-7", "kind": kind}, {"id": "vega", "kind": "independent"}]}
        at, water = {"place": "aurora", "party": "pilot-7"}, {"goods": [goods("water", 1, 9)], "by": [CASH]}
        help = lambda name, word, **rest: event(name, "collect", 3, {"from": [{"as": word}], "to": [{**CASH, "amount": "5"}]}, {"party": "pilot-7"}, **rest)
        rows = [START, event("b", "buy", 1, {"goods": [goods("water", 9, 90)], "by": [CASH]}, {"place": "aurora"}), event("s", "sell", 2, water, at), help("h", "support")]
        first = self.raw(rows, **ties("independent"))
        joins = event("j", "move", 9, {"cash": [{"place": "treasury", "amount": "50"}], "to": {"place": "wallet:pilot-7"}})
        added = self.raw([*rows, joins], prior=first, **ties("member"))
        self.assertEqual([json.loads(row)["id"] for row in added.splitlines()], ["j"])
        self.assertEqual(self.raw([*rows, joins], prior=first, **ties("independent")), added)
        self.refuse([*rows, joins], "s", "pilot-7 belongs to the same books", **ties("member"))
        self.refuse([*rows, joins], "h", "pilot-7 belongs to your own circle", **ties("related"))
        for name, row in {"a new sale": event("t", "sell", 9, water, at), "a corrected gift": help("h2", "support:late", known=9, revision=2, corrects="h")}.items():
            with self.subTest(refused=name):
                self.refused(self.run_book([*rows, row], prior=first, **ties("member")), row["id"], "pilot-7 belongs to")
        better = help("h2", "contributed", known=9, revision=2, corrects="h")
        self.expect([json.loads(row) for row in (first + self.raw([*rows, better], prior=first, **ties("member"))).splitlines()], {
            "cr equity:opening": -100000, "cr asset:cash treasury": 100000 - 90 + 9 + 5, "cr asset:stock aurora water": 80, "cr revenue:goods aurora water pilot-7": -9,
            "cr expense:goods aurora water pilot-7": 10, "cr equity:contributed pilot-7": -5})

    def test_a_price_is_good_for_a_day_at_least(self):
        self.with_limits()
        self.refuse([START], "Evidence stays fresh for a day at least", limits={"freshMs": str(WEEK // 7 - 1)})
        self.assertEqual(self.raw([START], limits={"freshMs": str(WEEK // 7)}), self.raw([START]))

    def test_plant_used_against_its_nature(self):
        ship = event("b", "buy", 1, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "90"}], "by": [CASH]}, {"place": "aurora"})
        dock = event("d", "buy", 1, {"plant": [{"lot": "dock-1", "item": "dock", "amount": "90", "life": {"in": "days", "units": "9"}}], "by": [CASH]}, {"place": "aurora"})
        at = {"lot": "ship-1"}
        berth = event("a", "begin", 1, {"as": "right", "cash": [{"place": "treasury", "amount": "90"}]}, {"place": "aurora", "lot": "berth-1", "item": "berth", "party": "empire"})
        self.refuses({
            "no lot": (event("x", "buy", 5, {"plant": [{"item": "hauler", "amount": "90"}], "by": [CASH]}), "A plant asset needs its own lot"),
            "no item": (event("x", "buy", 5, {"plant": [{"lot": "ship-2", "amount": "90"}], "by": [CASH]}), "Say which item ship-2 is"),
            "bought twice": ({**ship, "id": "x", "effectiveMs": "5", "observedMs": "5", "admittedMs": "5"}, "ship-1 exists already"),
            "other item": (event("x", "lose", 5, {"cause": "raid", "plant": [{"lot": "ship-1", "item": "dock"}]}), "ship-1 is hauler, not dock"),
            "other place": (event("x", "lose", 5, {"cause": "raid", "plant": [{"lot": "ship-1", "place": "quarry"}]}), "ship-1 is at aurora, not at quarry"),
            "never owned": (event("x", "sell", 5, {"plant": [{"lot": "ship-9", "amount": "9"}], "by": [CASH]}), "ship-9 has not begun"),
            "not plant": ([event("r", "begin", 2, {"as": "run"}, {"lot": "run-1"}), event("x", "wear", 5, {"units": "1", "into": [{"as": "wear"}]}, {"lot": "run-1"})],
                          "run-1 is no asset"),
            "no life": (event("x", "wear", 5, {"units": "1", "into": [{"as": "wear"}]}, at), "ship-1 has no stated life"),
            "wear into itself": (event("x", "wear", 5, {"units": "1"}, {"lot": "dock-1"}), "Wear goes to what the asset was used for"),
            "impaired twice over": (event("x", "impair", 5, {"plant": [{"lot": "ship-1", "amount": "91"}]}), "Only 90 is left to impair"),
            "ends nowhere": (event("x", "close", 5, {}, at), "Say in to where ship-1 goes, or in into where its cost goes"),
            "ends in itself": (event("x", "close", 5, {"into": [{"to": "ship-1"}]}, at), "ship-1 is closed"),
            "counted twice": (event("x", "count", 5, {"goods": [goods("hauler", 2, lot="ship-1")]}), "ship-1 is one asset that is here or missing"),
            "found again": (event("x", "gap", 5, {"how": "found", "goods": [goods("hauler", 1, lot="ship-1")]}), "ship-1 is one asset that is here or missing"),
            "missing twice": ([event("w", "gap", 4, {"how": "missing", "goods": [goods("hauler", 1, lot="ship-1")]}), event("x", "gap", 5, {"how": "missing", "goods": [goods("hauler", 1, lot="ship-1")]})], "ship-1 is closed"),
            "half a right": (event("x", "count", 5, {"goods": [goods("berth", 2, lot="berth-1")]}), "berth-1 is one asset that is here or missing"),
            "a right at another place": (event("x", "count", 5, {"goods": [goods("berth", 1, lot="berth-1")]}, {"place": "borealis"}), "berth-1 is at aurora, not at borealis"),
            "a right of another kind": (event("x", "count", 5, {"goods": [goods("licence", 1, lot="berth-1")]}), "berth-1 is berth, not licence"),
            "goods in a trip that has ended": ([event("t", "begin", 2, {"as": "run"}, {"lot": "trip-1", "place": "aurora"}), event("u", "close", 3, {}, {"lot": "trip-1"}),
                                                event("x", "count", 5, {"goods": [goods("ore", 1, lot="trip-1")]})], "trip-1 is closed"),
            "a right that has ended": ([event("w", "close", 4, {"into": [{"as": "upkeep"}]}, {"lot": "berth-1"}), event("x", "count", 5, {"goods": [goods("berth", 1, lot="berth-1")]})], "berth-1 is closed"),
            "a right that has ended, found": ([event("w", "close", 4, {"into": [{"as": "upkeep"}]}, {"lot": "berth-1"}), event("x", "gap", 5, {"how": "found", "goods": [goods("berth", 1, lot="berth-1")]})], "berth-1 is closed"),
            "nowhere": (event("x", "move", 5, {"plant": [{"lot": "ship-1"}]}), "Say in to where the asset goes"),
            "a purse": (event("x", "move", 5, {"cash": [{**{"place": "treasury"}, "amount": "9"}], "to": {"lot": "ship-1"}}), "ship-1 is an asset and holds no escrow"),
            "a hold": ([event("r", "begin", 2, {"as": "right", "life": {"in": "days", "units": "9"}}, {"lot": "permit-1"}), event("x", "move", 5, {"goods": [goods("ore", 1)], "to": {"lot": "permit-1"}}, {"place": "aurora"})],
                       "permit-1 holds no goods"),
            "life of a run": ([event("r", "begin", 2, {"as": "run"}, {"lot": "run-1"}), event("x", "amend", 5, {"life": {"in": "days", "units": "9"}}, {"lot": "run-1"})],
                              "Only an asset, a right or something prepaid has a life"),
            "a trip that is worth something at its end": (event("x", "begin", 5, {"as": "run", "residual": "9"}, {"lot": "run-1"}), "Only an asset, a right or something prepaid has a life"),
            "a gift without an end": (event("x", "begin", 5, {"as": "right"}, {"lot": "permit-1", "party": "empire"}), "What cost nothing and has no end leaves nothing to keep. Say how long it lasts")}, [ship, dock, berth])

    def test_goods_that_come_back(self):
        at = {"place": "aurora"}
        ore = event("b", "buy", 1, {"goods": [goods("ore", 9, 90)], "by": [CASH]}, at)
        sold = event("s", "sell", 2, {"goods": [goods("ore", 2, 50)], "by": [CASH]}, {**at, "party": "vega"})
        lost = event("l", "lose", 2, {"goods": [goods("ore", 3)], "cause": "raid"}, at)
        nobody = event("n", "sell", 2, {"goods": [goods("ore", 1, 20)], "by": [CASH]}, at)
        gas = event("g", "gain", 1, {"how": "mined", "goods": [goods("gas", 1, None)]}, at)
        back = lambda units, of, party="vega", amount=9: event("x", "buy", 5, {"goods": [goods("ore", units, amount, of=of)], "by": [CASH]}, {**at, "party": party})
        found = lambda how, units=1, item="ore", **rest: event("x", "gain", 5, {"how": how, "goods": [goods(item, units, **rest)]}, at)
        self.refuses({
            "more than was lost": (found("recovered", 4, of="l"), "Only 3 of ore are left that l lost"),
            "from somebody else": (back(1, "s", "kestrel"), "s went to vega, not to kestrel"),
            "from somebody else, when nothing is left": ([event("r", "buy", 4, {"goods": [goods("ore", 2, 9)], "by": [CASH]}, {**at, "party": "vega"}), back(1, "s", "kestrel")], "s went to vega, not to kestrel"),
            "for nobody knows how much": (back(1, "s", amount=None), "Nobody knows what was paid for the goods that came back. Write this without of"),
            "for goods that nobody priced": (event("x", "buy", 5, {"goods": [goods("ore", 2, of="s")], "give": [goods("gas", 1)]}, {**at, "party": "vega"}), "Nobody knows what was paid for the goods that came back"),
            "at the moment of the sale": (event("x", "buy", 2, {"goods": [goods("ore", 2, 9, of="s")], "by": [CASH]}, {**at, "party": "vega"}),
                                          "s is of the same moment, and what comes in counts first. Write this without of"),
            "sold to nobody known": (back(1, "n"), "n does not name who took the ore. Write this without of"),
            "for less than the buyer had paid": (event("x", "gain", 5, {"how": "contributed", "goods": [goods("ore", 2, 49)]}, {**at, "party": "vega"}), "vega had paid 50 for the ore that comes back, not 49"),
            "for more than the buyer had paid": (event("x", "gain", 5, {"how": "contributed", "goods": [goods("ore", 2, 51)]}, {**at, "party": "vega"}), "vega had paid 50 for the ore that comes back, not 51"),
            "an asset that leaves": (event("x", "sell", 5, {"plant": [{"lot": "ship-1", "amount": "9", "of": "s"}], "by": [CASH]}, {**at, "party": "vega"}), "Only an asset that comes back names another event"),
            "an asset in a swap": (event("x", "buy", 5, {"goods": [goods("ore", 1)], "give": [{"lot": "ship-1", "of": "s"}]}, {**at, "party": "vega"}), "Only an asset that comes back names another event"),
            "bought back what was lost": (back(1, "l"), "l lost these goods. Use gain as recovered"),
            "given back what was lost": (found("given", of="l", amount=None), "l lost these goods. Use gain as recovered"),
            "recovered from nowhere": (found("recovered"), "Goods that come back name in of the event that lost them"),
            "recovered at a price": (found("recovered", amount=5, of="l"), "The books work out this cost"),
            "recovered what was sold": (found("recovered", of="s"), "s sold or gave these goods. Use buy, or gain as given"),
            "recovered something else": (found("recovered", item="gas", of="l"), "l lost no gas")}, [ore, sold, lost, nobody, gas])

    def test_goods_given_for_goods(self):
        at = {"place": "aurora"}
        ore = event("b", "buy", 1, {"goods": [goods("ore", 9, 90)], "by": [CASH]}, at)
        swap = lambda give, **rest: event("x", "buy", 5, {"goods": [goods("gas", 3, **rest)], "give": [give]}, at)
        self.refuses({
            "with a price": (swap(goods("ore", 2), amount=30), "What you give decides this cost. Leave the amount out"),
            "given at a price": (swap(goods("ore", 2, 30)), "The books work out this cost"),
            "given with a weight": (swap({"lot": "ship-1", "weight": "1"}), "Only what shares an amount has a weight"),
            "an unknown price on top": (event("x", "buy", 5, {"goods": [goods("gas", 3)], "give": [goods("ore", 2)], "by": [CASH]}, at),
                                        "Neither side says how much"),
            "two names for the rest": (event("x", "buy", 5, {"goods": [goods("gas", 3)], "give": [goods("ore", 2)], "by": [{"as": "grant"}, {"as": "gain"}], "back": [{**CASH, "amount": "90"}]}, at),
                                       "Say in one line what the rest of the money is")}, [ore])

    def test_lines_that_say_two_things(self):
        at = {"place": "aurora"}
        ore = event("b", "buy", 1, {"goods": [goods("ore", 9, 90)], "plant": [{"lot": "ship-1", "item": "hauler", "amount": "90"}], "by": [CASH]}, at)
        cash = {**CASH, "amount": "9"}
        buy = lambda rows, **rest: event("x", "buy", 5, {"goods": rows, "by": [cash], **rest}, at)
        self.refuses({
            "amount and weight": (self.spend(into={"as": "fee", "amount": "9", "weight": "1"}), "Say an amount or a weight, not both"),
            "cost that falls due": (self.spend(into={"as": "fee", "dueMs": "9"}), "into: ", "Only a claim or a debt falls due"),
            "cash that falls due": (self.spend({**cash, "dueMs": "9"}), "Only a claim or a debt falls due"),
            "cost that builds up": (self.spend(into={"as": "fee", "evenly": "9"}), "into: ", "Only a claim or a debt builds up evenly"),
            "cash that builds up": (self.spend({**cash, "evenly": "9"}), "Only a claim or a debt builds up evenly"),
            "cost that explains": (self.spend(into={"as": "fee", "of": "b"}), "Only a gap names another event"),
            "cash into a lot": (self.spend({**cash, "to": "job-1"}), "by: Only a cost goes to a lot"),
            "cost to its own kind": (self.spend(into={"as": "kind"}), "Only the cost of a lot goes to its own kind"),
            "stock of nothing": (self.spend(into={"as": "stock"}, at=at), "Stock needs an item"),
            "two sums": (event("x", "pay", 5, {"from": [cash], "to": [{"as": "payable", "lot": "bill-1", "amount": "8"}]}), "The lines add up to 8, not to 9"),
            "opening without an amount": (event("x", "open", 5, {"into": [{"as": "fee"}, {"as": "fuel", "amount": "9"}]}, at), "An amount is missing"),
            "asset with an amount and a weight": (event("x", "buy", 5, {"plant": [{"lot": "ship-2", "item": "hauler", "amount": "9", "weight": "1"}], "by": [cash]}, at),
                                                  "plant: Say an amount or a weight, not both"),
            "weight that shares nothing": (event("x", "move", 5, {"plant": [{"lot": "ship-1", "weight": "1"}], "to": {"place": "quarry"}}, at),
                                           "Only what shares an amount has a weight"),
            "way it came": (buy([goods("ore", 1, how="made")]), "Only what a lot yields says how it came"),
            "charges on nothing": (event("x", "buy", 5, {"charges": [{"as": "fee", "amount": "9"}], "by": [cash]}, at), "Charges need the goods they were paid for"),
            "new asset with wear": (event("x", "buy", 5, {"plant": [{"lot": "ship-2", "item": "hauler", "amount": "9", "wear": "1"}], "by": [cash]}, at),
                                    "Only an opening balance has wear behind it"),
            "old asset with a life": (event("x", "sell", 5, {"plant": [{"lot": "ship-1", "amount": "9", "residual": "1"}], "by": [cash]}, at),
                                      "A known asset has its life already. Use amend"),
            "from nowhere": (event("x", "move", 5, {"goods": [goods("ore", 1)], "from": {}, "to": {"place": "quarry"}}, at), "from: A holding names a place or a lot"),
            "cash without an amount": (event("x", "move", 5, {"cash": [{"place": "treasury", "amount": None}], "to": {"place": "quarry"}}), "Cash needs a known positive amount"),
            "long name": (event("x", "use", 5, {"goods": [goods("o" * 181, 1)], "into": [{"as": "fuel"}]}, at), "The name of an item is too long"),
            "public name": (event("x", "achieve", 5, {"results": [{"metric": "guests" * 40, "amount": "1"}]}, at), "Invalid public identifier"),
            "move of nothing": (event("x", "post", 5, {"moves": [{"unit": "cr", "amount": "0", "from": {"account": "asset:cash"}, "to": {"account": "expense:fee"}}]}, at),
                                "A move needs a positive amount"),
            "evidence twice": (self.spend(evidence=["receipt-1", "receipt-1"]), "Repeated evidence reference")}, [ore])
        self.refuse([event("x", "spend", 5, {"by": [cash], "into": [{"as": "fee"}]}, known=9), event("y", "void", 5, {}, known=9, revision=2, corrects="x")],
                    "These events change nothing")

    def test_names_that_nothing_would_keep(self):
        aurora, cash = {"place": "aurora"}, {**CASH, "amount": "9"}
        ship = [{"lot": "ship-2", "item": "hauler", "amount": "9"}]
        before = [event("b", "buy", 1, {"goods": [goods("ore", 9, 90)], "plant": [{"lot": "ship-1", "item": "hauler", "amount": "90"}], "by": [CASH]}, aurora),
                  event("j", "begin", 2, {"as": "job", "goods": [goods("ore", 2)], "from": aurora}, {"lot": "job-1", "purpose": "plates", **aurora}),
                  event("m", "move", 3, {"cash": [{"place": "treasury", "amount": "9"}], "to": {"lot": "job-1"}}),
                  event("t", "begin", 3, {"as": "custody", "goods": [goods("glass", 6)]}, {"lot": "theirs-1", "party": "vega", **aurora})]
        buy = lambda charge: event("x", "buy", 5, {"goods": [goods("gas", 1, 9)], "charges": [{"as": "freight", "amount": "3", **charge}], "by": [CASH]}, aurora)
        move = lambda data, at=None: event("x", "move", 5, data, at)
        no = lambda account, word, name: f"{account} has no room for the {word} {name}. Say it in at"
        free = {"unit": "cr", "amount": "1", "from": {"account": "asset:cash", "place": "treasury", "party": "kestrel"}, "to": {"account": "asset:stock", "place": "aurora", "item": "ore"}}
        self.refuses({
            "who got the cash": (self.spend({**cash, "party": "kestrel"}), no("asset:cash", "party", "kestrel")),
            "where a bill stands": (self.spend({"as": "payable", "lot": "bill-1", "amount": "9", "place": "aurora"}), no("liability:payable", "place", "aurora")),
            "another place of an escrow": (self.spend({"as": "escrow", "lot": "job-1", "amount": "9", "place": "quarry"}), no("asset:restricted", "place", "quarry")),
            "who carried what was bought": (buy({"party": "kestrel"}), no("asset:stock", "party", "kestrel")),
            "what the cost of a job is for": (self.spend(into={"to": "job-1", "as": "fee", "purpose": "guest-water"}), no("asset:wip", "purpose", "guest-water")),
            "what the cost of stock is for": (self.spend(into={"as": "stock", "item": "ore", "purpose": "guest-water"}, at=aurora), no("asset:stock", "purpose", "guest-water")),
            "where interest was paid": (self.spend(into={"as": "interest", "place": "aurora"}), no("expense:interest", "place", "aurora")),
            "where interest was earned": (event("x", "earn", 5, {"services": [{"as": "interest", "item": "ore", "amount": "9"}], "by": [CASH]}), no("revenue:interest", "item", "ore")),
            "what the used goods were for": (event("x", "use", 5, {"goods": [goods("ore", 1, purpose="guest-water")], "into": [{"as": "fuel"}]}, aurora), no("asset:stock", "purpose", "guest-water")),
            "who moved the goods": (move({"goods": [goods("ore", 1, actor="pilot-1")], "to": {"place": "quarry"}}, aurora), no("asset:stock", "actor", "pilot-1")),
            "with whom a ship moved": (move({"plant": [{"lot": "ship-1", "party": "kestrel"}], "to": {"place": "quarry"}}), no("asset:plant", "party", "kestrel")),
            "two places of one till": (move({"cash": [{"lot": "job-1", "place": "treasury", "amount": "1"}], "to": {"place": "treasury"}}), no("asset:restricted", "place", "treasury")),
            "a free move": (event("x", "post", 5, {"moves": [free]}), no("asset:cash", "party", "kestrel")),
            "the place of a trip of time": (event("x", "work", 5, {"time": [{"as": "work", "amount": "9", "item": "ore"}]}, {"actor": "pilot-1"}), no("time:available", "item", "ore")),
            "the kind of a right": (event("x", "pay", 5, {"from": [CASH], "to": [{"as": "right", "lot": "berth-1", "item": "berth", "amount": "9"}]}, {"party": "vega"}), no("asset:right", "item", "berth")),
            "a job elsewhere": (event("x", "use", 5, {"goods": [goods("ore", 1)], "from": {"lot": "job-1", "place": "quarry"}, "into": [{"as": "fuel"}]}, aurora), "job-1 is at aurora, not at quarry"),
            "a ship of another kind": (move({"plant": [{"lot": "ship-1", "item": "scout"}], "to": {"place": "quarry"}}), "ship-1 is hauler, not scout"),
            "a ship from elsewhere": (move({"plant": [{"lot": "ship-1"}], "from": {"place": "quarry"}, "to": {"place": "borealis"}}), "Nothing here comes from quarry"),
            "a trip that takes nothing": (event("x", "begin", 5, {"as": "run", "from": {"place": "quarry"}}, {"lot": "trip-1", **aurora}), "Nothing here comes from quarry"),
            "goods of others from a shelf": (event("x", "begin", 5, {"as": "custody", "goods": [goods("glass", 6)], "from": {"place": "quarry"}}, {"lot": "theirs-2", "party": "vega", **aurora}), "Nothing here comes from quarry"),
            "a ship into a lot": (event("x", "buy", 5, {"plant": ship, "by": [CASH], "to": {"lot": "job-1"}}, aurora), "Nothing here goes to job-1"),
            "goods of others that explain": (move({"goods": [goods("glass", 1, lot="theirs-1", of="b")]}, aurora), "Goods of others explain no gap"),
            "a ship with a recipe": (event("x", "begin", 5, {"as": "plant", "goods": [goods("ore", 1)], "recipe": "melt"}, {"lot": "ore-1", **aurora}), "Say in makes what this recipe gives"),
            "a ship with a ship": (event("x", "begin", 5, {"as": "plant", "goods": [goods("ore", 1)], "with": "ship-1"}, {"lot": "ore-1", **aurora}), "Only a job, a trip or a building site has a ship or a machine"),
            **{f"{word} on a purchase": (buy({"as": word}), "Only fees, taxes and freight join the cost of what you buy. Tell the rest as spend") for word in ("premium", "distributed", "kind", "stock", "loss")},
            "a charge for a job": (buy({"to": "job-1"}), "Only fees, taxes and freight join the cost of what you buy")}, before)

    def test_what_one_line_cannot_keep_the_entry_does(self):
        aurora, whom = {"place": "aurora"}, {"party": "kestrel", "actor": "pilot-2", "purpose": "guest-water"}
        rows = [START, event("b", "buy", 1, {"goods": [goods("gas", 5, 300)], "by": [CASH]}, {**aurora, "party": "vega"}),
                event("f", "spend", 1, {"by": [{**CASH, "amount": "60"}], "into": [{"as": "stock", "item": "gas"}]}, {**aurora, **whom})]
        entries = self.book(rows)
        self.assertEqual(entries[-1]["at"], {**aurora, **whom})
        self.expect(entries, {"cr equity:opening": -100000, "cr asset:cash treasury": 99640, "cr asset:stock aurora gas": 360})
        used = lambda line, at: event("x", "use", 2, {"goods": [goods("gas", 5)], "into": [{"as": "fuel", **line}]}, {**aurora, **at})
        lost = lambda line, at: event("x", "lose", 2, {"cause": "raid", "goods": [goods("gas", 5, **line)]}, {**aurora, **at})
        for account, tell in (("expense:fuel", used), ("expense:loss:raid", lost)):
            for line, at in ((whom, {}), ({}, whom)):
                self.assertEqual(balances(self.book([*rows, tell(line, at)]))[f"cr {account} aurora gas guest-water pilot-2 kestrel"], 360)

    def test_assets_that_end_or_begin_wrongly(self):
        at = {"place": "aurora"}
        ship = event("b", "buy", 1, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": "90"}], "goods": [goods("probe", 3, 30)], "by": [CASH]}, at)
        job = event("j", "begin", 2, {"as": "job"}, {"lot": "job-1", "place": "aurora"})
        fund = event("m", "move", 3, {"cash": [{"place": "treasury", "amount": "5"}], "to": {"lot": "job-1"}})
        cost = event("f", "spend", 3, {"by": [{**CASH, "amount": "9"}]}, {"lot": "job-1"})
        plate = {"goods": [goods("plate", 1)], "final": True}
        self.refuses({
            "taken apart in part": (event("x", "yield", 5, {"goods": [goods("engine", 1, 9)], "left": "1"}, {"lot": "ship-1"}), "ship-1 is one asset. Taking it apart is final"),
            "two at once": (event("x", "begin", 5, {"as": "plant", "goods": [goods("probe", 2)], "from": at}, {"lot": "probe-1", **at}), "A plant asset begins as one unit of one item"),
            "landed": (event("x", "yield", 5, {"how": "landed", "plant": [{"lot": "ship-2", "item": "hauler"}], "final": True}, {"lot": "job-1"}), "A plant asset cannot be landed. Use move"),
            "amount in a job": (event("x", "yield", 5, {"goods": [goods("plate", 1, 9)], "final": True}, {"lot": "job-1"}), "The books work out this cost"),
            "a ship at a price": (event("x", "yield", 5, {"plant": [{"lot": "ship-2", "item": "hauler", "amount": "9"}], "final": True}, {"lot": "job-1", **at}), "The books work out this cost"),
            "kindless cost": ([cost, event("x", "close", 5, {"into": [{"as": "kind"}]}, {"lot": "job-1"})], "job-1 collected cost of no stated kind. Say in into where it goes"),
            "escrow left behind": ([fund, event("x", "yield", 5, plate, {"lot": "job-1"})], "job-1 still holds escrow")}, [ship, job])

    def test_gaps_explained_too_well(self):
        up = event("up", "gap", 1, {"how": "found", "cash": [{"place": "treasury", "amount": "50"}]})
        bill = {"services": [{"as": "berth"}], "by": [{"as": "gap", "of": "up", "place": "treasury", "amount": "51"}]}
        half = {**bill, "by": [{**bill["by"][0], "amount": "30"}]}
        self.refuses({
            "more than was open": (event("x", "earn", 1, bill, known=5), "up leaves 50 unexplained that way here"),
            "twice": ([event("h", "earn", 1, half, known=5), event("x", "earn", 1, half, known=6)], "up leaves 20 unexplained that way here"),
            "later than the gap": (event("x", "earn", 2, half, known=5), "A later event cannot explain up. Give it the time of up"),
            "earlier than the gap": (event("x", "earn", 0, half, known=5), "This happened before up. Write it without of"),
            "wrong way": (event("x", "spend", 1, {"by": [{"as": "gap", "of": "up", "place": "treasury", "amount": "5"}], "into": [{"as": "fee"}]}, known=5), "up leaves 0"),
            "nameless": (event("x", "earn", 1, {**bill, "by": [{"as": "gap", "place": "treasury", "amount": "5"}]}), "names in of the event that left the gap"),
            "not a gap": (self.spend({**CASH, "amount": "9", "of": "up"}), "Only a gap names another event"),
            "wrong kind": (event("x", "open", 5, {"goods": [goods("ore", 1, 9, of="up")]}), "These goods cannot explain a gap"),
            "goods never missing": (event("x", "use", 1, {"goods": [goods("ore", 1, of="up")], "into": [{"as": "fuel"}]}, {"place": "aurora"}), "up leaves only 0 missing here"),
            "found goods bought later": ([event("some", "gap", 1, {"how": "found", "goods": [goods("ore", 2)]}, {"place": "aurora"}),
                                          event("x", "buy", 5, {"goods": [goods("ore", 2, 9, of="some")], "by": [CASH]}, {"place": "aurora"})],
                                         "A later event cannot explain some. Give it the time of some"),
            "goods never found": (event("x", "buy", 1, {"goods": [goods("ore", 1, 9, of="up")], "by": [CASH]}, {"place": "aurora"}), "up found only 0 here")}, [up])

    def test_a_raw_move_explains_no_more_than_is_open(self):
        aurora, hole, shrunk = {"place": "aurora"}, {"account": "equity:unidentified", "place": "treasury"}, {"account": "expense:shrinkage"}
        post = lambda time, gap, unit, amount, a, b: event("x", "post", time, {"moves": [{"unit": unit, "amount": str(amount), "from": a, "to": b, "of": gap}]}, known=9)
        gone = [{"account": name, "place": "aurora"} for name in ("out:missing", "out:lost")]
        self.refuses({
            "more than was found": (post(1, "up", "cr", 51, {"account": "revenue:gain"}, hole), "up leaves 50 unexplained that way here"),
            "more than was missing": (post(3, "down", "cr", 21, hole, shrunk), "down leaves 20 unexplained that way here"),
            "wrong way": (post(1, "up", "cr", 5, hole, {"account": "expense:fee"}), "up leaves 0 unexplained that way here"),
            "more goods than were missing": (post(3, "down", "item:ore", 3, *gone), "down leaves 2 unexplained that way here")}, [
                event("b", "buy", 0, {"goods": [goods("ore", 9, 90)], "by": [CASH]}, aurora),
                event("up", "gap", 1, {"how": "found", "cash": [{"place": "treasury", "amount": "50"}]}),
                event("down", "gap", 2, {"how": "missing", "cash": [{"place": "treasury", "amount": "20"}], "goods": [goods("ore", 2)]}, aurora)])

    def test_claims_are_given_up_once(self):
        lent = {"as": "lent", "lot": "note-1"}
        loan = event("l", "pay", 1, {"from": [{**CASH, "amount": "100"}], "to": [lent]}, {"party": "vega"})
        doubt = lambda name, time, amount: event(name, "impair", time, {"claims": [{**lent, "amount": str(amount)}]}, {"party": "vega"})
        self.refuses({
            "twice": ([doubt("d", 2, 60), doubt("x", 3, 50)], "Only 40 is left to impair"),
            "before the doubt": ([doubt("d", 2, 10), event("x", "apply", 3, {"from": [{**lent, "amount": "20"}], "to": [{"as": "allowance", "lot": "note-1"}]}, {"party": "vega"})],
                                 "The allowance holds only 10. Impair the claim first")}, [loan])

    def test_corrections_that_do_not_fit(self):
        first = self.spend()
        again = lambda name, corrects, revision, time=5, known=9, kind="spend": \
            event(name, kind, time, first["data"] if kind == "spend" else {}, known=known, revision=revision, corrects=corrects)
        table = {
            "missing": ([again("y", "w", 2)], "y: The corrected event is missing"),
            "number": ([again("y", "x", 3)], "y: Correction out of order"),
            "time": ([again("y", "x", 2, time=6)], "y: A correction keeps the time of its event"),
            "kind": ([event("y", "work", 5, {"time": [{"as": "work", "amount": "9"}]}, {"actor": "pilot-1"}, known=9, revision=2, corrects="x")],
                     "y: A correction keeps the kind of its event"),
            "fork": ([again("y", "x", 2), again("z", "x", 2)], "z: Two corrections of one event"),
            "void is final": ([again("y", "x", 2, kind="void"), again("z", "y", 3)], "z: A void is final"),
            "backwards": ([again("y", "x", 2, known=9), again("z", "y", 3, known=8)], "z: Correction out of order"),
            "first of its name": ([event("y", "spend", 5, first["data"], corrects="x")], "y: Invalid revision link"),
            "says something": ([event("y", "void", 5, {"goods": [goods("ore", 1)]}, known=9, revision=2, corrects="x")], "y: ", "goods")}
        for name, (rows, *words) in table.items():
            with self.subTest(mistake=name):
                self.refuse([START, first, *rows], *words)

    def test_free_moves_keep_to_their_family(self):
        move = lambda unit, a, b: event("x", "post", 5, {"moves": [{"unit": unit, "amount": "5", "from": a, "to": b}]}, {"place": "treasury"})
        cash = {"account": "asset:cash"}
        self.refuses({
            "money into a promise": (move("cr", cash, {"account": "memo:contra"}), "cannot turn one kind of thing into another"),
            "money into goods": (move("cr", cash, {"account": "held:free"}), "Account cannot hold this unit"),
            "time into tokens": (move("ms", {"account": "time:available"}, {"account": "operator:spent"}), "cannot turn one kind of thing into another"),
            "own goods into custody": (move("item:ore", {"account": "held:free"}, {"account": "held:custody"}), "cannot turn one kind of thing into another"),
            "nowhere": (move("cr", cash, cash), "A move needs two different cells"),
            "more than there is": (move("item:ore", {"account": "held:free"}, {"account": "out:used"}), "Takes more than held:free holds"),
            "nameless gap": (event("x", "post", 5, {"moves": [{"unit": "cr", "amount": "5", "from": cash, "to": {"account": "expense:fee"}, "of": "up"}]},
                                   {"place": "treasury"}), "Only an unexplained amount names another event")})

    def test_numbers_that_no_book_can_keep(self):
        top = 2 ** 63 - 1
        given = lambda name, time, place: event(name, "gain", time, {"how": "given", "goods": [goods("glass", top, None)]}, {"place": place})
        both = [given("a", 2, "aurora"), given("x", 3, "foundry")]
        self.refuses({
            "one event": (self.spend({**CASH, "amount": str(top)}, {"as": "fee", "amount": str(top)}), "These numbers add up to more than the books can keep"),
            "one till": (event("x", "collect", 3, {"from": [{"as": "contributed"}], "to": [{**CASH, "amount": str(top)}]}, {"party": "pilot-9"}),
                         "asset:cash would pass the largest number the books can keep")})
        self.refuses({"one pool": (both, "held:free would pass the largest number the books can keep")}, pools="entity")
        dear = [{"item": "gem", "place": "aurora", "side": "ask", "price": str(9 * 10 ** 18), "depth": "5", "atMs": "1"}]
        self.refuses({"one price": (event("x", "buy", 3, {"goods": [goods("gem", 2), goods("ore", 1)], "by": [CASH], "total": "9"}, {"place": "aurora"}),
                                    "These prices add up to more than the books can keep")}, quotes=dear)
        self.assertEqual(balances(self.book([START, *both]))["item:glass held:free foundry"], top)


class Schema(Case):
    def test_the_schema_says_what_the_engine_reads(self):
        Draft202012Validator.check_schema(SCHEMA)
        self.assertEqual(SCHEMA["properties"]["kind"]["enum"], KINDS)
        for name, about, needs, takes in re.findall(r'kind\("([a-z]+)", (true|false), &\[(.*?)\], &\[(.*?)\]\)', WORDS):
            shape, needs, takes = SCHEMA["$defs"][name], re.findall(r'"(\w+)"', needs), re.findall(r'"(\w+)"', takes)
            self.assertEqual((shape.get("required", []), set(shape["properties"])), (needs, {*needs, *takes, "note", "basis"}), name)
            rule = next(rule["then"] for rule in SCHEMA["allOf"] if rule["if"]["properties"]["kind"]["const"] == name)
            self.assertEqual("at" in rule.get("required", []), about == "true", name)
            self.assertEqual("effectiveMs" in rule["properties"], name in re.findall(r'"(\w+)"', re.search(r"const TIMED: .*? = \[(.*?)\];", WORDS)[1]), name)
        body = lambda name: re.search(rf"const {name}: .*?= \[(.*?)\];", WORDS, re.S)[1]
        table = lambda name: re.findall(r'\("(\w+)", "', body(name))
        words = lambda name: re.match(r"\^\((.*?)\)", SCHEMA["$defs"][name]["properties"]["as"]["pattern"])[1].split("|")
        listed = lambda name: re.findall(r'"(\w+)"', body(name))
        self.assertEqual((words("money"), words("cost"), words("charge")), (table("MONEY"), table("COST") + ["stock", "kind"], listed("LANDS")))
        self.assertEqual(SCHEMA["$defs"]["begin"]["properties"]["as"]["enum"], re.findall(r'Shell \{ name: "(\w+)"', WORDS))
        self.assertEqual(SCHEMA["$defs"]["gain"]["properties"]["how"]["enum"], listed("GAINS"))
        self.assertEqual(SCHEMA["$defs"]["yield"]["properties"]["how"]["enum"], listed("YIELDS"))
        self.assertEqual(SCHEMA["$defs"]["time"]["properties"]["as"]["enum"], listed("ACTIVITIES"))
        shapes = (ROOT / "crates/book/src/shape.rt").read_text()
        reads = lambda name: set(re.findall(r'"(\w+)"', re.search(rf"pub fn {name}\(&.*?only\(row, &DIMS, &\[(.*?)\]\)", shapes, re.S)[1]))
        lines = lambda *names: {key for name in names for key in SCHEMA["$defs"][name]["properties"]} - set(DIMS.values())
        self.assertEqual([lines("goods"), lines("plant"), lines("money", "cost", "income")], [reads("goods"), reads("plant"), reads("line")])

    def test_the_schema_refuses_what_the_engine_does_not_read(self):
        good = event("x", "spend", 5, {"by": [{**CASH, "amount": "9"}], "into": [{"as": "fee"}]})
        SHAPE.validate(good)
        for wrong in ({**good, "colour": "red"}, {**good, "kind": "teleport"}, {**good, "data": {"into": [{"as": "fee"}]}},
                      {**good, "data": {**good["data"], "colour": "red"}}, {**good, "data": {"by": []}}, {**good, "effectiveMs": 5},
                      {**good, "data": {"by": [{"as": "wallet"}]}}, {**good, "data": {"by": [{**CASH, "amount": "0"}]}},
                      *({**good, "kind": "buy", "data": {"goods": [goods("ore", 1)], "charges": [charge]}} for charge in ({"as": "premium", "amount": "9"}, {"to": "job-1", "as": "fee", "amount": "9"}, {"as": "fee"})),
                      {**good, "kind": "yield", "data": {"final": True}}):
            self.assertFalse(SHAPE.is_valid(wrong), wrong)


class Examples(Case):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "examples/book"))
        import make
        cls.make = make

    def journal(self, name):
        rows = [json.loads(row) for row in (ROOT / "examples/book" / name).read_text().splitlines()]
        return self.book(rows, **json.loads((ROOT / "examples/book/policy.json").read_text()))

    def named(self, entries):
        total = defaultdict(int)
        for entry in dated(entries):
            for move in entry["moves"]:
                for sign, end in ((-1, move["from"]), (1, move["to"])):
                    dims = {**entry["at"], **{key: value for key, value in end.items() if key != "account"}}
                    takes = TAKES[code(end)]
                    where = [f"{DIMS[mark]}={dims[DIMS[mark]]}" for mark in "pilqaw" if mark in takes and dims.get(DIMS[mark])]
                    total[" ".join([move["unit"], end["account"], *where])] += sign * int(move["amount"])
        return {cell: amount for cell, amount in total.items() if amount}

    def test_the_files_are_what_the_generator_writes(self):
        for name, text in self.make.files().items():
            self.assertEqual((ROOT / "examples/book" / name).read_text(), text, name)
        kept = {f"cases/{path.name}" for path in (ROOT / "examples/book/cases").iterdir()}
        self.assertEqual(kept, {name for name in self.make.files() if name.startswith("cases/")})

    def test_every_minimum_case_of_the_standard_is_booked(self):
        table = STANDARD.split("Minimum cases for independent implementations", 1)[1].split("\n#", 1)[0]
        listed = set(range(1, len(re.findall(r"^\| ", table, re.M))))
        tested = {int(name.split("_")[1]) for name in dir(MinimumCases) if re.match(r"test_\d+_", name)}
        self.assertGreaterEqual(len(listed), 10)
        self.assertLessEqual(listed, tested | set(self.make.MINIMUM))
        self.assertLessEqual({name for names in self.make.MINIMUM.values() for name in names}, {case["file"] for case in self.make.CASES})

    def test_every_worked_example_ends_with_the_balances_worked_out_by_hand(self):
        for name, wanted in json.loads((ROOT / "examples/book/expected.json").read_text()).items():
            with self.subTest(example=name):
                kinds = {(cell.split(" ")[0], " memo:" in cell) for cell in wanted}
                got = {cell: str(amount) for cell, amount in self.named(self.journal(f"cases/{name}.ndjson")).items()}
                self.assertEqual({cell: amount for cell, amount in got.items() if (cell.split(" ")[0], " memo:" in cell) in kinds}, wanted)

    def test_a_worked_example_looks_right_at_an_earlier_time_too(self):
        earlier = json.loads((ROOT / "examples/book/earlier.json").read_text())
        self.assertGreater(len(earlier), 2)
        for name, times in earlier.items():
            entries = self.journal(f"cases/{name}.ndjson")
            for time, wanted in times.items():
                with self.subTest(example=name, time=time):
                    got, units = self.named([entry for entry in entries if int(entry["effectiveMs"]) <= int(time)]), {cell.split(" ")[0] for cell in wanted}
                    self.assertEqual({cell: str(amount) for cell, amount in got.items() if cell.split(" ")[0] in units and " memo:" not in cell}, wanted)

    def test_every_row_of_the_event_finder_gives_its_moves(self):
        entries = defaultdict(list)
        for entry in self.journal("finder.ndjson"):
            entries[entry["id"].split("/")[0]].append(entry)
        self.assertEqual(sum(balances([entry for some in entries.values() for entry in some], ["cr"]).values()), 0)
        _, ids = self.make.found()
        for row, names in zip(self.make.FINDER, ids):
            with self.subTest(row=row["title"]):
                made = {(code(move["from"]), code(move["to"]), move["unit"].startswith("unpriced:"))
                        for name in names for entry in entries[name] for move in entry["moves"]}
                seen = {f"{a} → {b}" for a, b, blank in made if not blank}
                told = {move for move in seen if "memo:" not in move and move.split(" → ")[0] != move.split(" → ")[1]}
                wanted = set(row["moves"])
                self.assertEqual(wanted - seen, set())
                self.assertEqual(told - wanted, set())

    @unittest.skipUnless("## Annex A" in STANDARD, "this copy of the standard has no event finder")
    def test_the_event_finder_is_the_one_of_the_standard(self):
        theirs, section = {}, None
        for text in STANDARD.split("## Annex A", 1)[1].split("## Annex B", 1)[0].splitlines():
            if text.startswith("### "):
                section = text[4:]
            elif text.startswith("| ") and not text.startswith("| What happened"):
                title, credits, goods, _ = (cell.strip() for cell in text.strip("|").split("|"))
                theirs[section, title] = {f"{a} → {b}" for a, b in re.findall(r"`([a-z]+:[a-z]+) → ([a-z]+:[a-z]+)`", credits + goods)}
        mine = {(row["section"], row["title"]): set(row["moves"]) for row in self.make.FINDER}
        self.assertEqual(set(mine), set(theirs))
        roundabout = {("It arrives at an own place", "asset:restricted → asset:stock"), ("Sell a wreck to a yard, keep its modules", "asset:wip → expense:goods")}
        self.assertEqual({(name[1], move) for name, moves in theirs.items() for move in moves - mine[name]}, roundabout)


class Lantern(Case):
    @classmethod
    def setUpClass(cls):
        cls.home = ROOT / "examples/lantern"
        sys.path.insert(0, str(cls.home))
        import world
        cls.world, cls.told = world, world.told()
        cls.rows = [json.loads(row) for row in (cls.home / "events.ndjson").read_text().splitlines()]
        cls.policy, cls.day_three = (json.loads((cls.home / name).read_text()) for name in ("policy.json", "day-3.policy.json"))
        cls.expected = json.loads((cls.home / "expected.json").read_text())

    def journal(self):
        return self.book(self.rows, **self.policy)

    def ends(self, entries, until=None):
        total = defaultdict(int)
        for entry in dated(entries):
            for move in entry["moves"] if until is None or int(entry["effectiveMs"]) <= until else []:
                for sign, end in ((-1, move["from"]), (1, move["to"])):
                    dims = {**entry["at"], **{key: value for key, value in end.items() if key != "account"}}
                    where = [f"{DIMS[mark]}={dims[DIMS[mark]]}" for mark in "pilqaw" if mark in TAKES[code(end)] and dims.get(DIMS[mark])]
                    total[" ".join([move["unit"], end["account"], *where])] += sign * int(move["amount"])
        return {cell: amount for cell, amount in total.items() if amount}

    def report(self, command, policy):
        (self.folder / "journal.ndjson").write_text(self.raw(self.rows, **self.policy))
        (self.folder / "report.json").write_text(json.dumps(policy))
        result = subprocess.run([BINARY, command, self.folder / "journal.ndjson", self.folder / "report.json"], text=True, capture_output=True)
        if "is not built yet" in result.stderr:
            self.skipTest(f"This program has no {command}")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_the_files_are_what_the_generator_writes(self):
        for name, text in self.world.files().items():
            self.assertEqual((self.home / name).read_text(), text, name)

    def test_the_public_files_are_what_the_log_gives(self):
        if not self.world.feed.BUILDER.is_file():
            self.skipTest("examples/public/make.py is not here")
        fresh = self.world.feed.files(self.world.feed.BUILDER)
        top = {name.split("/")[0] for name in fresh}
        self.assertEqual({str(path.relative_to(self.home / "public")) for name in top for path in (self.home / "public" / name).rglob("*") if path.is_file()}, set(fresh))
        for name, content in fresh.items():
            kept = (self.home / "public" / name).read_bytes()
            if name.endswith(".gz"):
                self.assertEqual(gzip.decompress(kept), gzip.decompress(content), name)
            elif name.startswith("saved/"):
                self.assertEqual(kept, content, name)

    def test_the_world_uses_the_whole_language(self):
        self.assertTrue(150 <= len({row["id"] for row in self.rows}) <= 300)
        self.assertEqual(set(KINDS) - {row["kind"] for row in self.rows}, {"post"})
        self.assertEqual({row["data"]["as"] for row in self.rows if row["kind"] == "begin"}, set(re.findall(r'Shell { name: "(\w+)"', WORDS)))

    def test_every_closing_amount_is_the_one_worked_out_by_hand(self):
        entries = self.journal()
        ends = self.ends(entries)
        self.assertEqual({cell: str(amount) for cell, amount in ends.items() if cell.startswith("cr ") and not cell.startswith("cr memo:contra")}, self.expected["closing"])
        held = {re.sub(r"item:(\S+) held:free place=(\S+)", r"\2 \1", cell): str(units) for cell, units in ends.items() if " held:free " in cell}
        self.assertEqual(held, self.expected["held"])
        for cell, amount in self.expected["closing"].items():
            self.assertEqual(int(amount) < 0, cell.split(" ")[1].startswith(("asset:wear", "asset:writedown", "liability:", "equity:opening", "equity:contributed", "equity:unidentified", "revenue:")), cell)

    def test_the_books_say_what_was_there_every_night_but_for_one_sale(self):
        entries, spots, wrong = self.journal(), {spot for _, spot, _ in self.told.changes}, {}
        for day in range(2, 12):
            moment = self.world.moment(f"{day} 00:00")
            ends = self.ends(entries, moment)
            for spot in spots:
                place, _, item = spot.partition(" ")
                booked = ends.get(f"item:{item} held:free place={place}" if item else f"cr asset:cash place={place}", 0)
                if booked != self.told.there(spot, f"{day} 00:00"):
                    wrong[day, spot] = booked - self.told.there(spot, f"{day} 00:00")
        self.assertEqual(wrong, {(day, "wallet:pilot-4"): 3900 for day in (9, 10, 11)})

    def test_the_public_log_tells_the_same_days_but_for_one_sale(self):
        voided = {row["corrects"] for row in self.rows if row["corrects"]}
        rows = {row["id"]: row for row in self.rows if row["id"] not in voided}.values()
        clock = lambda ms: datetime.fromtimestamp(int(ms) // 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ours = lambda name: name.startswith("pilot-")
        jobs = {row["at"]["lot"] for row in rows if row["kind"] == "begin" and row["data"]["as"] == "job"}
        fills = lambda kind: {(clock(row["effectiveMs"]), row["at"]["party"], line["item"], int(line["units"]), int(line["amount"])): row["id"]
                              for row in rows if row["kind"] == kind and row["data"].get("goods") for line in row["data"]["goods"]}
        seen = lambda mine, other: {(row["at"], row[other], row["item"], row["quantity"], 100 * row["quantity"] * row["price"]) for row in self.told.public if row["kind"] == "fill" and ours(row[mine])}
        self.assertEqual(set(fills("buy")), seen("buyer", "seller"))
        sold, posted = fills("sell"), seen("seller", "buyer")
        self.assertEqual({sold[fill] for fill in set(sold) - posted}, {"plates-sold-3"})
        self.assertEqual(posted - set(sold), {("2026-12-08T20:00:00Z", "vega", "plate", 20, 20000)})
        landed = [(clock(row["effectiveMs"]), row["at"].get("actor"), line["item"], int(line["units"]), row["data"].get("how"), row["at"].get("lot"))
                  for row in rows if row["kind"] in ("yield", "gain") for line in row["data"].get("goods", [])]
        public = lambda kind: {(row["at"], row["by"], row["item"], row["units"]) for row in self.told.public if row["kind"] == kind}
        self.assertEqual({row[:4] for row in landed if row[5] in jobs}, public("craft"))
        self.assertEqual({row[:4] for row in landed if row[4] == "mined" or row[2] == "ore" and row[1] == "pilot-2"}, public("mine"))
        missions = {(clock(row["effectiveMs"]), int(line["amount"])) for row in rows if row["kind"] == "earn" for line in row["data"]["services"] if line["as"] == "mission"}
        self.assertEqual(missions, {(row["at"], 100 * row["reward"]) for row in self.told.public if row["kind"] == "mission"})
        hours = defaultdict(int)
        for row in rows:
            for line in row["data"].get("time", []):
                hours[row["at"]["actor"], clock(row["effectiveMs"])] += int(line["amount"])
        self.assertEqual(dict(hours), {(row["by"], row["at"]): 1000 * row["seconds"] for row in self.told.public if row["kind"] == "fly"})

    def test_booking_every_evening_gives_the_journal_of_one_run(self):
        whole, text = self.raw(self.rows, **self.policy), ""
        policy = {key: value for key, value in self.policy.items() if key != "prior"}
        for day in range(2, 13):
            known = [row for row in self.rows if int(row["admittedMs"]) < self.world.moment(f"{day} 00:00")]
            text += self.raw(known, prior=text or None, **policy)
        self.assertEqual(text, whole)

    def test_every_story_names_events_that_happened(self):
        used = [name for story in self.world.stories.STORIES for pattern in story["events"] for name in self.world.stories.names(self.rows, pattern) or [f"{pattern} is missing"]]
        self.assertEqual(set(used) - {row["id"] for row in self.rows}, set())

    def test_the_sums_of_the_guide_are_right(self):
        text, checked = re.sub(r"(?<=\d)(?: [a-z]+(?:-\d+)?)+(?= [×+−=])", "", (self.home / "README.md").read_text()), 0
        for left, right in re.findall(r"((?:[−(]|\d)[\d,. ×÷+−()]*[\d)])\s*(?:<br/>)?= (−?[\d,]+(?:\.\d+)?)", text):
            sums = re.sub(r"[\d,]*\d(?:\.\d+)?", lambda number: f"Fraction('{number[0].replace(',', '')}')", left)
            value = eval(sums.replace("×", "*").replace("÷", "/").replace("−", "-"), {"Fraction": Fraction})
            self.assertEqual(value, Fraction(right.replace(",", "").replace("−", "-")), f"{left} = {right}")
            checked += 1
        self.assertGreater(checked, 20)

    def test_the_flows_show_every_leak(self):
        flows = self.report("flows", self.policy)
        self.assertEqual({row["id"]: row["verdict"] for row in flows["purposes"]}, self.expected["verdicts"])
        found = [row for row in flows["findings"]]
        wanted = [{key: value for key, value in leak.items() if key != "story"} for leak in self.expected["leaks"]]
        for leak in wanted:
            match = next((row for row in found if row["kind"] == leak["kind"] and row["amount"] == leak["amount"]), None)
            self.assertIsNotNone(match, leak)
            self.assertEqual({key: match.get(key) or value for key, value in leak.items()}, leak)
            found.remove(match)
        self.assertEqual(found, [])

    def test_the_close_shows_every_story(self):
        close = self.report("close", self.policy)
        self.assertEqual([row["id"] for row in close["checks"] if not row["holds"]], [])
        self.assertEqual(close["result"]["net"], self.expected["net"])
        paid = {row["subject"]: (row["value"], row["firm"]) for row in close["verdicts"] if row["id"].startswith("pays:purpose:")}
        for name, (value, firm) in paid.items():
            if name in self.expected["results"]:
                self.assertEqual((value, firm), (self.expected["results"][name], name != "lamps"), name)
        exchange = {row["subject"]: row["amount"] for row in close["public"] if row["metric"] == "exchange_credits_earned"}
        self.assertEqual((exchange["faction:lantern"], exchange["player:pilot-4"]), ("176000", "144000"))

    def test_day_three_is_restated(self):
        close = self.report("close", self.day_three)
        lines = {row["line"]: row for row in [*close["position"], *close["performance"]]}
        lines["result"] = {"prior": {side: close["result"]["prior"][side]["net"] for side in ("then", "now")}}
        self.assertEqual({name: lines[name]["prior"] for name in self.expected["dayThree"]}, self.expected["dayThree"])


class Page(Case):
    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / "docs/events.md").read_text()
        body = lambda name: re.search(rf"const {name}: .*?= \[(.*?)\];", WORDS, re.S)[1]
        cls.words = {name: re.findall(r'\("(\w+)", "([a-z:]+)"\)', body(name)) for name in ("MONEY", "COST", "INCOME")}
        short = lambda name: {":".join(account.split(":")[:2]) for _, account in cls.words[name]}
        cls.families = {
            "money": short("MONEY"), "cost": short("COST") | {"asset:wip", "asset:plant", "asset:right", "asset:advance", "asset:stock"},
            "income": short("INCOME") | {"revenue:service"}, "till": {"asset:cash", "asset:restricted"},
            "state": {f"held:{word}" for word in ("free", "reserved", "transit", "away", "custody", "service")}}

    def table(self, text, head):
        found = re.search(re.escape(f"| {' | '.join(head)} |") + r"\n\|[-|:]+\n((?:\|.*\n)+)", text)
        return [[cell.strip() for cell in row.strip("|").split("|")] for row in found[1].splitlines()]

    def named(self, text):
        found = set(re.findall(r"`([a-z]+:[a-z]+)`", text))
        for word in re.findall(r"\*(\w+)\*", text):
            found |= self.families[word]
        return found

    def rows(self, text, head=("What", "From", "To", "Here")):
        return [(row[0], self.named(row[1]), self.named(row[2]), *row[3:]) for row in self.table(text, head)]

    def story(self):
        rows, first = [], {}
        for block in re.findall(r"```json\n(.*?)```", self.text, re.S):
            for line in block.splitlines() if '"format"' not in block else []:
                row, now = json.loads(line), 1000 * (len(rows) + 1)
                old = first.get(row.get("corrects") or next(iter(re.findall(r'"of":"([^"]+)"', line)), None))
                first[row["id"]] = event(row["id"], row["kind"], int(old["effectiveMs"]) if old else now, row["data"], row.get("at"), known=now,
                                         revision=2 if "corrects" in row else 1, corrects=row.get("corrects"))
                rows.append(first[row["id"]])
        return rows

    def amounts(self, entry, rows):
        shown = lambda pair: any(pair[0] in row[1] and pair[1] in row[2] for row in rows)
        total = defaultdict(int)
        for move in entry["moves"]:
            pair = (code(move["from"]), code(move["to"]))
            if not pair[0].startswith("memo:") or shown(pair):
                total[move["unit"], pair] += int(move["amount"])
        return dict(total)

    def told(self, text):
        for amount, word in re.findall(r"([\d,.]+) ([a-z ]+)", text):
            scale = {"cr": 100, "h": 3600000}.get(word, 1)
            name = {"h": "ms", "lot": "count", "times": "count"}.get(word, word).replace("unpriced ", "unpriced:")
            yield name, round(float(amount.replace(",", "")) * scale)

    def compare(self, entry, rows, title):
        left = self.amounts(entry, rows)
        for what, start, end, here in rows:
            for name, amount in self.told(here):
                fits = [key for key, value in left.items() if value == amount and key[1][0] in start and key[1][1] in end
                        and name in (key[0], key[0].split(":")[-1] if not key[0].startswith("unpriced:") else None)]
                self.assertTrue(fits, f"{title}: {what}: {name} {amount} not in {left}")
                left.pop(fits[0])
        self.assertEqual(left, {}, title)

    def test_the_story_of_the_page_gives_the_moves_of_the_page(self):
        rows = self.story()
        entries = {entry["id"]: entry for entry in self.book(rows)}
        self.assertEqual(len(entries), len(rows))
        sections = re.findall(r"### `(\w+)`\n(.*?)(?=\n###? )", self.text, re.S)
        self.assertEqual([name for name, _ in sections], [row[1].strip("[`").split("`")[0] for row in self.table(self.text, ("You want to say", "Kind", "Its lines, needed ones in bold"))])
        self.assertEqual({name for name, _ in sections}, set(KINDS))
        for name, text in sections:
            with self.subTest(kind=name):
                last = json.loads(re.search(r"```json\n(.*?)```", text, re.S)[1].splitlines()[-1])
                self.assertEqual(last["kind"], name)
                self.compare(entries[last["id"]], self.rows(text), name)
        found = self.text[self.text.index("## What nobody can explain"):]
        self.compare(entries["guest-9"], self.rows(found), "explained")
        self.assertEqual(open_items(entries.values()), {"count-1:0": ("missing", 1000), "leak-1:0": ("missing", 150)})

    def test_every_move_of_every_test_stands_in_the_table_of_its_kind(self):
        MADE.clear()
        for case in (Kinds, MinimumCases, Back, Friends, Holds, Prices, Unknown, Things, Works, Unseen, Time, Examples):
            unittest.defaultTestLoader.loadTestsFromTestCase(case).run(unittest.TestResult())
        heads = ("When", "The first entry now says", "On the day it comes back", "What was a loan", "What goes back to its seller or giver")
        shared, kept, home, lent, forth = (self.rows(self.text, (head, "From", "To")) for head in heads)
        fits = lambda pair, some: [row for row in some if pair[0] in row[1] and pair[1] in row[2]]
        idle = lambda rows, *names: [row[0] for row in rows if not any(fits(pair, [row]) for name in names for pair in MADE[name])]
        back, away = ("buy", "gain", "begin", "pay", "apply"), ("sell", "buy", "use", "close")
        for name in KINDS:
            text = self.text[self.text.index(f"### `{name}`"):]
            rows = self.rows(text)
            more = shared + (home if name in back else []) + (kept + forth if name in away else []) + (lent if name in ("use", "close", "pay", "spend", "gain", "collect") else [])
            with self.subTest(kind=name):
                self.assertEqual({pair for pair in MADE[name] if name != "post" and not fits(pair, rows + more)}, set())
                self.assertEqual(idle(rows, name) if name != "void" else [], [])
        self.assertEqual(idle(shared, *KINDS) + idle(home, *back) + idle(kept, *KINDS, "corrected") + idle(lent, *KINDS, "corrected") + idle(forth, *away), [])

    def test_the_tables_of_words_and_lots_are_those_of_the_engine(self):
        section = lambda start, end: self.text[self.text.index(start):self.text.index(end)]
        pairs = lambda text: sorted(re.findall(r"`(\w+)` → `([a-z:]+)`", text))
        self.assertEqual(pairs(section("### Money words", "### Cost words")), sorted(self.words["MONEY"]))
        self.assertEqual(pairs(section("### Cost words", "| Instead of a cost word")), sorted(self.words["COST"]))
        shells = re.findall(r'Shell \{ name: "(\w+)", stores: \w+, held: "([a-z:]*)", used: "([a-z:]*)", cost: "([a-z:]*)", made: "(\w*)"', WORDS)
        lots = self.table(self.text, ("`begin` `as`", "For", "Goods wait as", "Goods used become", "Cost gathers in", "What it brings came as"))
        made = lambda word: f"in:{word}" if word not in ("", "landed") else word
        self.assertEqual([[cell.strip("`") for cell in [row[0], *row[2:]]] for row in lots],
                         [[name, held, used, ":".join(cost.split(":")[:2]), made(came)] for name, held, used, cost, came in shells])
        for name, needs, takes in re.findall(r'kind\("([a-z]+)", \w+, &\[(.*?)\], &\[(.*?)\]\)', WORDS):
            row = next(row for row in self.table(self.text, ("You want to say", "Kind", "Its lines, needed ones in bold")) if row[1].startswith(f"[`{name}`]"))
            bold = " ".join(re.findall(r"\*\*(.*?)\*\*", row[2])).split()
            self.assertEqual((bold, re.sub(r"\*\*.*?\*\*", "", row[2]).split()), (re.findall(r"\w+", needs), re.findall(r"\w+", takes)), name)

    def test_the_table_of_gifts_is_what_the_engine_takes(self):
        words = lambda cell: set(re.findall(r"`(\w+)`", cell))
        rows, seen = self.table(self.text, ("The other side", "Gives you", "Gets from you")), set()
        parties = [{"id": f"some-{kind}", "kind": kind} for who, *_ in rows for kind in sorted(words(who) - {"unknown"})]
        for who, gives, gets in rows:
            for kind in sorted(words(who)):
                seen.add(kind)
                names = ["unknown", "stranger", None] if kind == "unknown" else [f"some-{kind}"]
                for name, word in product(names, ("contributed", "support", "grant", "distributed", "aid")):
                    at, money = {"party": name} if name else {}, [{**CASH, "amount": "9"}]
                    row = (event("x", "collect", 5, {"from": [{"as": word}], "to": money}, at) if word in ("contributed", "support", "grant")
                           else event("x", "spend", 5, {"by": money, "into": [{"as": word}]}, at))
                    result = self.run_book([START, row], parties=parties)
                    with self.subTest(party=name, word=word):
                        self.assertEqual(result.returncode == 0, word in words(gives) | words(gets), result.stderr)
        self.assertEqual(seen, {"self", "member", "related", "independent", "autonomous", "authority", "unknown"})

    def test_the_table_of_goods_that_come_back_gives_its_numbers(self):
        water = lambda units, amount: {"goods": [goods("water", units, amount)], "by": [CASH]}
        vega, cents = {"place": "aurora", "party": "vega"}, self.cents
        start = [START, event("b", "buy", 1, water(10, 10000), {"place": "aurora"}), event("s", "sell", 2, water(10, 20000), vega)]
        rows = self.table(self.text, ("10 water that cost 100.00 cr went to Vega for 200.00 cr. Vega sells you", "Sales left", "Other cost", "Gain", "Stock"))
        self.assertGreater(len(rows), 3)
        for told, sales, cost, gain, stock in rows:
            with self.subTest(row=told):
                units, amount = re.fullmatch(r"(\d+) for ([\d.]+) cr", told).groups()
                cells = balances(self.book([*start, event("r", "buy", 3, water(int(units), cents(amount)), vega)]), {"cr"})
                held = lambda name: sum(value for key, value in cells.items() if key.startswith(f"cr {name}"))
                self.assertEqual([-held("revenue:goods"), held("expense:other"), -held("revenue:gain"), held("asset:stock")], [cents(sales), cents(cost), cents(gain), cents(stock)])

    def test_the_table_of_sales_out_of_a_hold_gives_its_numbers(self):
        named, cents = {"At `aurora`": "aurora", "At `borealis`": "borealis", "At a place that nobody names": Holds.HOLD}, self.cents
        head = "[10 crates cost 100.00 cr](../examples/book/cases/308-sold-from-the-hold.ndjson) at Aurora and go into a hold. A trip to Borealis costs 8.00 cr. Then they are sold out of the hold"
        rows = self.table(self.text, (head, "Cost of sales", "Freight"))
        self.assertEqual({row[0] for row in rows}, set(named))
        for place, cost, freight in rows:
            with self.subTest(place=place):
                trip = [Holds.trade(self, "own", "buy", 1, 10, 10000, "aurora", Holds.HOLD), *Holds.trip(self, "out-1", 2, 800, Holds.HOLD, Holds.HOLD, "aurora", "borealis")]
                cells = balances(self.book([START, *trip, Holds.trade(self, "s", "sell", 4, 10, 20000, named[place], Holds.HOLD, "kestrel")], **Holds.SPOTS), {"cr"})
                told = lambda account: sum(amount for key, amount in cells.items() if key.startswith(f"cr {account} "))
                self.assertEqual((told("expense:goods"), told("expense:freight")), (cents(cost.split(" = ")[-1]), cents(freight)))

    def test_the_table_of_goods_that_go_back_gives_its_numbers(self):
        plates = lambda name, kind, time, units, amount, party=None: event(name, kind, time, {"goods": [goods("plate", units, amount)], "by": [CASH]}, {"place": "aurora", "party": party} if party else {"place": "aurora"})
        start, cents = [START, plates("own", "buy", 1, 10, 8000), plates("more", "buy", 2, 10, 21000, "pilot-5")], self.cents
        rows = self.table(self.text, ("10 plates cost 80.00 cr. Pilot-5 sells you 10 more for 210.00 cr. Then you sell", "Sales", "Cost of sales", "Other cost", "Gain", "Stock"))
        self.assertGreater(len(rows), 4)
        for told, *amounts in rows:
            with self.subTest(row=told):
                units, party, amount = re.fullmatch(r"(\d+) to (pilot-5|somebody else) for ([\d.]+) cr", told).groups()
                cells = balances(self.book([*start, plates("sale", "sell", 3, int(units), cents(amount), party.replace("somebody else", "vega"))], parties=Friends.TIES), {"cr"})
                held = lambda name: sum(value for key, value in cells.items() if key.startswith(f"cr {name}"))
                self.assertEqual([-held("revenue:goods"), held("expense:goods"), held("expense:other"), -held("revenue:gain"), held("asset:stock")], [cents(cell) for cell in amounts])

    def test_the_table_of_two_days_gives_its_numbers(self):
        head = "[On day 7](../examples/book/cases/806-next-day.ndjson) 10 plates that cost 80.00 cr go to Vega for 100.00 cr. On day 8 they come back for 101.00 cr"
        rows = {row[0]: [self.cents(cell.replace("−", "-")) for cell in row[1:]] for row in self.table(self.text, (head, "Result of the day", "Stock", "Of it with Vega", "Owed to Vega"))}
        make = Examples.setUpClass() or Examples.make
        entries, day = self.book([json.loads(row) for row in make.files()["cases/806-next-day.ndjson"].splitlines()], **make.policy()), 86_400_000
        told = {"Day 7, as known on day 7": (7, 7), "Day 7, as known on day 8": (7, 8), "Day 8": (8, 8)}
        self.assertEqual(set(rows), set(told))
        for name, (until, known) in told.items():
            sums = lambda last: balances([entry for entry in entries if int(entry["admittedMs"]) <= known * day and int(entry["effectiveMs"]) <= last * day], {"cr"})
            held = lambda last, *heads: sum(amount for key, amount in sums(last).items() if key.startswith(tuple(f"cr {head}" for head in heads)))
            result = held(until - 1, "revenue", "expense") - held(until, "revenue", "expense")
            with self.subTest(row=name):
                self.assertEqual(rows[name], [result, held(until, "asset:stock"), held(until, "asset:stock aurora plate e2"), -held(until, "liability:borrowed e2 vega")])

    def test_the_table_of_gifts_to_friends_gives_its_numbers(self):
        rows, cents = self.table(self.text, ("10 plates that cost 80.00 cr go to a friend for nothing", "`distributed`", "`expense:impairment:price`")), self.cents
        self.assertEqual(len(rows), 5)
        for told, friend, loss in rows:
            bids = [quote("plate", cents(price), int(units)) for units, price in re.findall(r"take (?:all )?(\d+) at ([\d.]+) cr", told)]
            percent = re.findall(r"(\d+) %", told)
            last = [event("gas", "gain", 1, {"how": "mined", "goods": [goods("gas", 1, None)]}, {"place": "aurora"}), event("last", "sell", 1, {
                "goods": [goods("gas", 1, 10000)], "by": [CASH], "charges": [{"as": "fee", "amount": f"{part}00"} for part in percent]}, {"place": "aurora"})]
            self.assertEqual((not bids, not percent), (told == "Nobody bids", "fee" not in told))
            with self.subTest(row=told):
                cells = balances(self.book([START, Friends.PLATES, *(last if percent else []), Friends.gift(self, "g", 2, 10)], parties=Friends.TIES, quotes=bids))
                self.assertEqual((cells["cr equity:distributed pilot-5"], cells.get("cr expense:impairment:price aurora plate pilot-5", 0)), (cents(friend), cents(loss)))

    def test_the_table_of_loans_gives_its_numbers(self):
        day = 24 * 3600 * 1000
        rows = self.table(self.text, ("Pilot-5, a friend, pays in 500.00 cr on day 2. On day 5 the friend gets back", "`contributed`", "`distributed`", "`borrowed` on day 4"))
        self.assertEqual([self.cents(row[0]) for row in rows], [0, 20000, 50000, 70000])
        comes = event("in", "collect", 2 * day, {"from": [{"as": "contributed", "amount": "50000"}], "to": [CASH]}, {"party": "pilot-5"})
        for told, stays, shared, owed in rows:
            goes = event("out", "pay", 5 * day, {"from": [{**CASH, "amount": str(self.cents(told))}], "to": [{"as": "distributed"}]}, {"party": "pilot-5"})
            entries = self.book([START, comes, *([goes] if self.cents(told) else [])], parties=Friends.TIES)
            then, now = balances([entry for entry in entries if int(entry["effectiveMs"]) <= 4 * day]), balances(entries)
            with self.subTest(row=told):
                self.assertEqual([-now.get("cr equity:contributed pilot-5", 0), now.get("cr equity:distributed pilot-5", 0), -then.get("cr liability:borrowed pilot-5", 0)],
                                 [self.cents(stays), self.cents(shared), self.cents(owed)])

    def cents(self, text):
        return round(100 * float(re.findall(r"-?[\d.]+", text)[-1])) if text else 0

    def test_every_link_of_the_page_leads_somewhere(self):
        slug = lambda title: re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
        plain = re.sub(r"```.*?```", "", self.text, flags=re.S)
        titles = {slug(title.strip()) for title in re.findall(r"^#+ (.*)$", plain, re.M)}
        links = set(re.findall(r"\]\(([^)]+)\)", plain))
        self.assertGreater(len(links), 60)
        self.assertEqual({link for link in links if link.startswith("#") and link[1:] not in titles}, set())
        self.assertEqual({link for link in links if not link.startswith("#") and not (ROOT / "docs" / link.split("#")[0]).exists()}, set())

    def test_the_messages_of_the_page_are_messages_of_the_engine(self):
        texts = [text for path in sorted((ROOT / "crates/book/src").glob("*.rt")) for text in re.findall(r'"((?:[^"\\]|\\.)*)"', path.read_text()) if " " in text]
        for _, message in self.table(self.text, ("Mistake", "Message")):
            shapes = [".*".join(re.escape(part) for part in re.split(r"\{[^}]*\}", text)) for text in texts]
            said = re.sub(r"^Line \d+: \w+: ", "", message.strip("`"))
            self.assertTrue(any(re.fullmatch(shape, text) for shape in shapes for text in (said, message.strip("`")) if len(shape) > 12), message)


class Heard(Case):
    def test_every_refusal_has_a_planted_mistake(self):
        HEARD.clear()
        for case in (Kinds, Unknown, Works, Time, Refused):
            unittest.defaultTestLoader.loadTestsFromTestCase(case).run(unittest.TestResult())
        said = "\n".join(HEARD)
        missing = []
        for path in sorted((ROOT / "crates/book/src").glob("*.rt")):
            for text in re.findall(r'"((?:[^"\\]|\\.)*)"', path.read_text()):
                parts = [re.escape(part) for part in re.split(r"\{[^}]*\}", text)]
                if " " in text and max(map(len, parts)) > 7 and text not in GUARDS and not re.search(".*".join(parts), said):
                    missing.append(f"{path.name}: {text}")
        if "limits" in self.run_book([START], limits={"idleMs": None}).stderr:
            missing.remove("lib.rt: Evidence stays fresh for a day at least")
        self.assertEqual(missing, [])


class Short(Exception):
    pass


def twin(value):
    if isinstance(value, dict):
        copied = value.copy()
        copied.update({key: twin(held) for key, held in value.items() if isinstance(held, (dict, list, set))})
        return copied
    return [twin(held) for held in value] if isinstance(value, list) else value.copy() if isinstance(value, set) else value


def near(amount, whole, part):
    return (whole // 2 + amount * part) // whole if whole else 0


def rounded(amount, weights):
    marks = [near(amount, sum(weights), sum(weights[:end])) for end in range(len(weights) + 1)]
    return [high - low for low, high in zip(marks, marks[1:])]


def hopes(bid, quotes):
    now, offers = int(bid["atMs"]), []
    for place in {quote["place"] for quote in quotes}:
        seen = [quote for quote in quotes if (quote["side"], quote["item"], quote["place"]) == ("ask", bid["item"], place) and 0 <= now - int(quote["atMs"]) <= 24 * 3600 * 1000]
        newest = [quote for quote in seen if quote["atMs"] == max((quote["atMs"] for quote in seen), key=int) and quote["price"] != "0"]
        offers += [(place != bid["place"], int(quote["price"])) for quote in newest for _ in range(int(quote["depth"] or 0))]
    wanted = [price for _, price in sorted(offers)[:int(bid["depth"] or 0)]]
    return 2 * int(bid["price"]) * len(wanted) < sum(wanted)


SHIPS, PORTS = ("hold:pilot-1", "hold:pilot-2"), {"locker-1": "aurora"}
SPOTS = [{"id": "treasury", "parent": None, "kind": "account"}, *({"id": name, "parent": None, "kind": "station"} for name in ("aurora", "quarry", "foundry")),
         *({"id": name, "parent": None, "kind": "ship"} for name in SHIPS), {"id": "locker-1", "parent": "aurora", "kind": "storage"}]


class Oracle:
    def __init__(self, entity, quotes=()):
        self.entity, self.cells, self.lots, self.gaps, self.force = entity, defaultdict(int), {}, defaultdict(int), False
        self.homes, self.fed, self.fares, self.trips, self.deals, self.came, self.nights, self.dues = {}, set(), defaultdict(int), [], [], [], [], []
        self.strays, self.undone, self.served, self.waiting, self.rode = {}, {}, defaultdict(int), [], 0
        self.found, self.over, self.labels, self.inside = set(), set(), {}, defaultdict(list)
        self.quotes = [quote for quote in quotes if quote["side"] == "ask" or not hopes(quote, quotes)]

    def taken(self, item, units, side, now, keeps=lambda place, amount: amount, once=False):
        offers = []
        for place in {quote["place"] for quote in self.quotes}:
            seen = [(mark, quote) for mark, quote in enumerate(self.quotes) if (quote["item"], quote["side"], quote["place"]) == (item, side, place) and int(quote["atMs"]) <= now]
            newest = max((int(quote["atMs"]) for _, quote in seen), default=0)
            if now - newest <= 24 * 3600 * 1000:
                prices = [(int(quote["price"]), mark) for mark, quote in seen if int(quote["atMs"]) == newest and quote["price"] != "0"
                          for _ in range(int(quote["depth"] or 0) - (self.served[mark] if once else 0))]
                offers += [(-keeps(place, price), place, -price, mark) if side == "bid" else (price, place, price, mark) for price, mark in prices]
        return [(place, abs(price), mark) for _, place, price, mark in sorted(offers)[:units]]

    def worth(self, taken, keeps=lambda place, amount: amount):
        return sum(keeps(spot, sum(price for place, price, _ in taken if place == spot)) for spot in {place for place, *_ in taken})

    def keeps(self, now):
        last = lambda place: [due for due in self.dues if due[1] == place and due[0] < now][-1:]
        return lambda place, amount: amount - sum(near(amount, sold, paid) for _, _, sold, paid in last(place))

    def port(self, *spots):
        return next((PORTS.get(spot, spot) for spot in spots if spot and spot not in SHIPS), None)

    def shelf(self, e, row, side):
        return row.get("place") or e["data"].get(side, {}).get("place") or e["at"].get("place")

    def departs(self, e, station, item, units, cost):
        if station and units:
            self.trips.append([int(e["effectiveMs"]), e["id"], station, item, units, cost])

    def boards(self, e, spot, item, units, cost):
        if spot in SHIPS:
            self.departs(e, self.port(e["at"].get("place")), item, units, cost)

    def arrives(self, e, station, item, units, cost, moved):
        now, back, before = int(e["effectiveMs"]), 0, 0
        for trip in sorted(self.trips, key=lambda trip: trip[:2]) if station else []:
            some = min(trip[4], units - back)
            if trip[2:4] == [station, item] and now - trip[0] <= WEEK and some:
                part = near(trip[5], trip[4], some)
                trip[4], trip[5], back, before = trip[4] - some, trip[5] - part, back + some, before + part
        return min(max(near(cost, units, back) - before, 0), near(moved, units, back))

    def unloads(self, e, spot, item, units, cost, moved, place):
        if spot not in SHIPS:
            return 0
        over, purse = self.arrives(e, self.port(e["at"].get("place")), item, units, cost, moved), self.pool(spot, item)[2]
        self.put("cr", "expense:freight", over, place or e["at"].get("place"), item, e["at"].get("party"))
        self.cells[purse] -= over
        self.fares[purse] -= over
        return over

    def learn(self, e, before):
        grown = {key: amount - before.get(key, 0) - self.undone.get(key, 0) for key, amount in self.cells.items()}
        sold, paid = defaultdict(int), sum(amount for key, amount in grown.items() if key.startswith(("cr expense:fee", "cr expense:tax")))
        for key, amount in grown.items():
            if key.startswith("cr revenue:goods "):
                sold[self.port(key.split(" ")[2], e["at"].get("place"))] -= amount
        whole = sum(sold.values())
        if whole > 0:
            self.dues += [(int(e["effectiveMs"]), place, whole, min(max(paid, 0), whole)) for place, amount in sold.items() if amount > 0]

    def fair(self, e, rows, amount, side, costs):
        units, kinds = [int(row.get("units", 1)) for row in rows], [row.get("item") for row in rows]
        seen, worth = [0] * len(rows), [0] * len(rows)
        for kind in set(kinds) if len(set(kinds)) > 1 else ():
            mine = [count if own == kind else 0 for own, count in zip(kinds, units)]
            taken = self.taken(kind, sum(mine), side, int(e["effectiveMs"]))
            seen = [old + new for old, new in zip(seen, rounded(len(taken), mine))]
            worth = [old + new for old, new in zip(worth, rounded(self.worth(taken), mine))]
        if not any(seen):
            return [(part, 0) for part in rounded(amount, units)]
        free = [0 if cost is not None else count - known for count, known, cost in zip(units, seen, costs)]
        worth = [value + near(cost or 0, count, count - known) for value, cost, count, known in zip(worth, costs, units, seen)]
        if amount <= sum(worth) or not any(free):
            return list(zip(rounded(amount, worth), free))
        return [(value + more, 0) for value, more in zip(worth, rounded(amount - sum(worth), free))]

    def key(self, unit, account, *dims):
        return " ".join([unit, account, *[d for d in dims if d]])

    def put(self, unit, account, amount, *dims):
        self.cells[self.key(unit, account, *dims)] += amount

    def pool(self, place, item, lot=""):
        site, run = "" if self.entity else place, lot.startswith("haul")
        state, own = "held:transit" if run else "held:reserved" if lot else "held:free", lot if run else ""
        mine = lambda key: key.startswith(f"item:{item} held:") and (key.endswith(f" {lot}") if run else key.split(" ")[1] not in ("held:transit", "held:job") and (self.entity or key.split(" ")[2] == place))
        return (self.key(f"item:{item}", state, place, lot), self.key(f"unpriced:{item}", "held:transit" if run else "held:free", site, own),
                self.key("cr", "asset:stock", site, item, own), sum(units for key, units in self.cells.items() if mine(key)))

    def promised(self, e):
        d, word = e["data"], {line.get("as") for line in e["data"].get("into", [])}
        rows = d.get("goods", []) if e["kind"] == "sell" or e["kind"] == "use" and word & {"aid", "distributed"} else d.get("give", [])
        shelves = [self.shelf(e, row, "from") for row in rows]
        return [(spot, self.port(spot, e["at"].get("place")), row["item"], int(row["units"]), e["kind"] == "use") for spot, row in zip(shelves, rows) if "party" in e["at"]]

    def match(self, e, place, item, units, lot, gift, spent):
        now, party, found = int(e["effectiveMs"]), e["at"].get("party"), []
        for mark, came in sorted(enumerate(self.came), key=lambda row: (row[1]["lot"] != lot, row[1]["time"], row[1]["name"], row[0])):
            left, amount = came["left"] - spent[mark][0], came["amount"] - spent[mark][1]
            some = min(left, units - sum(row[1] for row in found))
            fits = (came["party"], came["item"]) == (party, item) and now - WEEK <= came["time"] <= now and (gift or not came["giver"])
            if some and fits and (party not in STRANGERS or not item or None in (came["place"], place) or came["place"] == place):
                found.append((mark, some, near(amount, left, some)))
                spent[mark] = [spent[mark][0] + some, spent[mark][1] + found[-1][2]]
        return found

    def claims(self, item, name=None):
        spent, waits = defaultdict(lambda: [0, 0]), []
        for other in self.waiting:
            for spot, place, kind, units, gift in self.promised(other) if name is None or other["id"] < name else []:
                if kind == item:
                    rows = self.match(other, place, item, units, None, gift, spent)
                    waits.append((spot, sum(row[1] for row in rows), sum(row[2] for row in rows)))
        return spent, waits

    def free(self, place, item, lot, waits):
        held, blank, cost, total = self.pool(place, item, lot)
        void, worth, there = self.cells[blank], self.cells[cost], {}
        for spot, some, price in [] if lot.startswith("haul") else waits:
            if some and (self.entity or spot == place):
                lies = there.setdefault(spot, self.cells[self.pool(spot, item)[0]])
                there[spot] = max(lies - some, 0)
                total -= lies - there[spot]
                void, worth = min(void, total), max(worth - price, 0) if total else 0
        return self.cells[held] if lot else there.get(place, self.cells[held]), total, void, worth

    def reach(self, place, item, lot, lack):
        if lack > 0:
            if not self.force:
                raise Short
            held, blank, *_ = self.pool(place, item, lot)
            self.cells[held] += lack
            self.cells[blank] += lack
            for unit in ("item", "unpriced"):
                self.put(f"{unit}:{item}", "in:found", -lack, place, lot)
        return max(lack, 0)

    def take(self, *what, **where):
        return self.lift(*what, **where)[:2]

    def lift(self, place, item, units, lot="", e=None, site=None):
        held, blank, cost, _ = self.pool(place, item, lot)
        here, total, void, worth = self.free(place, item, lot, self.claims(item)[1])
        lack = self.reach(place, item, lot, units - here)
        empty, paid, rides = (near(some, total + lack, units) for some in (void + lack, worth, min(self.fares[cost], worth)))
        over = self.unloads(e, place, item, units, paid, rides, site) if e else 0
        self.stow((held, blank, cost), -units, -empty, over - paid)
        self.fares[cost] -= rides - over
        self.rode = rides - over
        return empty, paid - over, rides - over

    def settle(self, e, rows):
        lent = owed = 0
        for mark, some, part in rows:
            came = self.came[mark]
            came.update(left=came["left"] - some, amount=came["amount"] - part)
            if came["giver"]:
                self.cells[came["giver"]] += part
                self.nights.append((came["time"], int(e["effectiveMs"]), came["giver"], self.key("cr", "liability:borrowed", came["party"]), part))
                lent, owed = lent + some, owed + part
        return lent, owed

    def forth(self, e, place, item, units, gift=False, site=None):
        party, (held, blank, cost, _), (spent, waits) = e["at"].get("party"), self.pool(place, item), self.claims(item, e["id"])
        rows = self.match(e, self.port(place, e["at"].get("place")), item, units, None, gift, spent)
        same, worth = sum(row[1] for row in rows), sum(row[2] for row in rows)
        if not same:
            return dict(units=0, worth=0, owed=0, blank=0, cost=0)
        here, total, void, value = self.free(place, item, "", waits)
        lack = self.reach(place, item, "", same - here)
        stays = total + lack - same
        gone, hollow = min(worth, value) if stays else value, max(void + lack - stays, 0)
        gone -= self.unloads(e, place, item, same, gone, max(min(self.fares[cost], value) - (value - gone), 0), site)
        self.stow((held, blank, cost), -same, -hollow, -gone)
        self.fares[cost] = min(self.fares[cost], self.cells[cost])
        lent, owed = self.settle(e, rows)
        for word, some, empty in (("in:given", lent, near(hollow, same, lent)), ("in:bought", same - lent, hollow - near(hollow, same, lent))):
            self.out(item, some, empty, word, place, party)
        return dict(units=same, worth=worth, owed=owed, blank=hollow, cost=gone)

    def swapped(self, e, place, item, lot, blank, cost, gift=False):
        rows, party = self.match(e, place, item, 1, lot, gift, defaultdict(lambda: [0, 0])), e["at"].get("party")
        if not rows:
            return None
        other = self.came[rows[0][0]]["lot"]
        berth, gone = self.home({"place": self.homes[other][0]}, {"item": item, "lot": other}) if other != lot else [None], cost
        if self.cells.get(berth[0]):
            gone, void = min(rows[0][2], self.cells[berth[2]]), self.cells.get(berth[1], 0)
            self.stow(berth, 0, blank - void, cost - gone)
            blank = void
        lent, owed = self.settle(e, rows)
        self.out(item, 1, blank, "in:given" if lent else "in:bought", place, lot, party)
        return dict(units=1, worth=rows[0][2], owed=owed, blank=blank, cost=gone)

    def even(self, cost, price, *dims):
        self.put("cr", "expense:other" if cost > price else "revenue:gain", cost - price, *dims)

    def handed(self, e, sent, word, place, item, lot, party):
        lent, paid = near(sent["cost"], sent["worth"], sent["owed"]), sent["worth"] - sent["owed"]
        self.even(lent, sent["owed"], place, item, lot, party)
        self.even(sent["cost"] - lent, paid, place, item, lot, party)
        dims = (party,) if word == "distributed" else (place, item, lot, party)
        self.put("cr", "equity:distributed" if word == "distributed" else "expense:aid", paid - self.repay(e, paid), *dims)

    def give(self, place, item, units, blank, cost, lot="", fare=0):
        self.fares[self.pool(place, item, lot)[2]] += fare
        self.stow(self.pool(place, item, lot), units, blank, cost)

    def stow(self, keys, units, blank, cost):
        for key, amount in zip(keys, (units, blank, cost)):
            self.cells[key] += amount

    def carry(self, e, item, units, start, end, lots=("", ""), paid=0):
        blank, cost, inside = self.lift(start, item, units, lots[0])
        rest = [None if lot.startswith("haul") else place for place, lot in zip((start, end), lots)]
        ports, ships = [spot and self.port(spot, other, e["at"].get("place")) for spot, other in (rest, rest[::-1])], [spot in SHIPS for spot in rest]
        stops = [("in", ports[0])] * ships[0] + [("out", ports[0]), ("pay", None), ("in", ports[1])] * (ports[0] != ports[1]) + [("out", ports[1])] * ships[1]
        over, now = 0, [cost, inside]
        for step, station in stops:
            if step == "pay":
                now = [now[0] + paid, now[1] + paid]
            elif step == "out":
                self.departs(e, station, item, units, now[0])
            else:
                less = self.arrives(e, station, item, units, *now)
                over, now = over + less, [now[0] - less, now[1] - less]
        self.put("cr", "expense:freight", over, end, item, lots[1] or lots[0])
        self.give(end, item, units, blank, cost + paid - over, lots[1], inside + paid - over)

    def out(self, item, units, blank, account, *dims):
        self.put(f"item:{item}", account, units, *dims)
        self.put(f"unpriced:{item}", account, blank, *dims)

    def pay(self, place, amount):
        self.put("cr", "asset:cash", -amount, place)

    def level(self):
        for key in [k for k, v in self.cells.items() if k.startswith("cr asset:cash ") and v < 0]:
            self.put("cr", "equity:unidentified", self.cells[key], key.rsplit(" ", 1)[1])
            self.cells[key] = 0

    def ends(self, e, group):
        kind, at, d = e["kind"], e["at"], e["data"]
        berths = {ship["lot"]: (other["at"]["place"], ship["item"]) for other in group if other["kind"] in ("buy", "gain") for ship in other["data"].get("plant", [])}
        site = lambda place: "" if self.entity else place
        shelves = lambda rows, place, lot="": {("on", lot or site(row.get("place", place)), row["item"]) for row in rows}
        pools = lambda rows, place, lot="": {("in", lot if lot.startswith("haul") else site(row.get("place", place)), row["item"]) for row in rows}
        whole = lambda *hold: shelves(*hold) | pools(*hold)
        rows, ships, own = d.get("goods", []), [ship["lot"] for ship in d.get("plant", [])], at.get("lot", "")
        lots = {line["to"] for line in d.get("into", []) if "to" in line} | ({own} if own else set())
        feeds, draws, firm, last = {e["id"]}, set(), {line["of"] for line in [*d.get("by", []), *rows] if "of" in line}, set()
        comes, goes = kind in ("buy", "gain"), kind in ("sell", "use", "lose")
        if comes or kind == "gap" and d["how"] == "found":
            feeds |= whole(rows, self.shelf(e, {}, "to"))
        if goes or kind == "gap" and d["how"] == "missing":
            draws |= whole(rows, *(("foundry", d["from"]["lot"]) if "lot" in d.get("from", {}) else (self.shelf(e, {}, "from"),)))
        draws |= whole(d.get("give", []), at.get("place"))
        if kind in ("move", "begin") and rows:
            here, there = (rows, d["from"]["place"]), (rows, at["place"], own) if kind == "begin" else (rows, d["to"]["place"])
            if shelves(*here) != shelves(*there):
                same = pools(*here) == pools(*there)
                draws, feeds = draws | (shelves if same else whole)(*here), feeds | (shelves if same else whole)(*there)
        if kind == "begin":
            feeds |= {("begun", own)}
        else:
            firm |= {("begun", lot) for lot in lots}
        if kind == "yield":
            feeds |= whole(rows, d.get("to", {"place": "foundry"})["place"])
            draws |= whole([*d.get("used", []), *({"item": row["item"]} for row in rows if row.get("how") == "landed")], "foundry", own)
        if kind in ("yield", "close"):
            last = {("used", own)}
        else:
            feeds |= {("used", lot) for lot in lots}
        busy = {d["with"]} if "with" in d else set(ships) if kind == "move" else set()
        firm, feeds = firm | {("begun", ship) for ship in busy}, feeds | {("used", ship) for ship in busy}
        feeds |= {("begun", ship) for ship in ships} if comes else set()
        firm |= {("begun", ship) for ship in ships} if goes else set()
        last |= {("used", ship) for ship in ships} if goes else set()
        given = {line.get("as") for line in [*d.get("from", []), *d.get("to", []), *d.get("into", [])] if isinstance(line, dict)}
        party = at.get("party")
        asked = lambda place: {place, None} if place else {"anywhere"}
        wants = lambda party, item="", place=None: {("deal", party, item, spot) for spot in (asked(place) if item and party in STRANGERS else {None})} if party else set()
        brings = lambda item="", place=None: {("deal", party, item, spot) for spot in ({place, "anywhere"} if item and party in STRANGERS else {None})} if party else set()
        if kind == "buy" or d.get("how") in ("contributed", "given"):
            for row in [*rows, *d.get("plant", [])]:
                feeds |= brings(row["item"], self.port(self.shelf(e, row, "to"), at.get("place")))
        if d.get("how") in ("contributed", "given") or given & {"contributed", "support"}:
            feeds |= brings()
        if given & {"distributed", "aid"}:
            draws |= wants(party)
        for _, place, item, *_ in self.promised(e):
            draws |= wants(party, item, place)
        for lot in ships if kind == "sell" else [own] if kind == "close" else []:
            draws |= wants(party, "hauler", self.homes.get(lot, berths.get(lot, (None,)))[0])
        feeds |= {("in", site(spot), item) for other in group for spot, place, item, *_ in self.promised(other) if wants(other["at"]["party"], item, place) & feeds}
        return feeds, draws | firm | last, firm | last

    def run(self, events):
        for time in sorted({int(e["effectiveMs"]) for e in events}):
            now = sorted((e for e in events if int(e["effectiveMs"]) == time), key=lambda e: e["id"])
            for group in ([e for e in now if e["kind"] != "count"], [e for e in now if e["kind"] == "count"]):
                self.instant(group)
                self.level()
        return {k: v for k, v in self.cells.items() if v}

    def instant(self, group):
        ends = {e["id"]: self.ends(e, group) for e in group}
        left, tried, moved = list(group), [], False
        waits = lambda e, firm=False: [o for o in left if o is not e and ends[o["id"]][0] & ends[e["id"]][2 if firm else 1]]

        def behind(e):
            found, new = [e], waits(e)
            while new:
                found += new
                new = [o for o in {x["id"]: x for y in new for x in waits(y)}.values() if o not in found]
            return sorted(found, key=lambda o: o["id"])

        def circle():
            for e in left:
                ring = behind(e)
                if e not in tried and not [o for o in ring if o in tried]:
                    ring = min((behind(o) for o in ring), key=len)
                    return [o for o in ring if not waits(o, True)] or ring
            return []

        while left:
            ready = [e for e in left if e not in tried and not waits(e)][:1]
            if not ready and moved and tried:
                tried, moved = [], False
                continue
            for e in ready or circle():
                ready, self.waiting = [e], [o for o in left if o is not e]
                if self.attempt(e, False):
                    left.remove(e)
                    moved = True
                else:
                    tried.append(e)
            if not ready:
                for e in sorted(tried, key=lambda e: e["id"]):
                    self.waiting = [o for o in left if o is not e]
                    if self.attempt(e, True):
                        break
                else:
                    raise StopIteration
                left.remove(e)
                tried.remove(e)
                moved = True

    def attempt(self, e, force):
        self.undone = defaultdict(int)
        kept, self.force = twin({name: value for name, value in vars(self).items() if name not in ("quotes", "entity", "force", "waiting")}), force
        try:
            for lot in [e["at"].get("lot"), *(ship["lot"] for ship in e["data"].get("plant", [])), *(line.get("to") for line in e["data"].get("into", []))]:
                self.back(lot)
            getattr(self, "do_" + e["kind"])(e, e["at"], e["data"])
            self.learn(e, kept["cells"])
            return True
        except (Short, KeyError):
            vars(self).update(kept)
            return False

    def enter(self, lot):
        if lot not in self.lots:
            if not self.force:
                raise Short
            if lot in self.over:
                raise KeyError(lot)
            self.lots[lot], self.homes[lot] = 0, None if lot.startswith("haul") else "foundry"
            self.found.add(lot)

    def stand(self, lot, e, leaves=False):
        place, item = self.homes.get(lot, (None, "hauler"))
        if lot in self.homes and self.cells.get(self.key(f"item:{item}", "held:service", place, lot)):
            return
        if not self.force:
            raise Short
        if lot in self.homes and not leaves:
            raise KeyError(lot)
        shelf = self.labels.pop(lot, None)
        spot = shelf or e["at"].get("place") or place
        self.stow(self.home({"place": spot}, {"item": item, "lot": lot}), 1, 1, 0)
        if shelf:
            self.label(lot, spot, -1)
        else:
            self.out(item, -1, -1, "in:found", spot, lot)

    def label(self, lot, spot, units):
        self.put("item:hauler", "held:free", units, spot, lot)
        self.put("unpriced:hauler", "held:free", units, "" if self.entity else spot, lot)

    def do_open(self, e, at, d):
        for line in d["balances"]:
            self.put("cr", "asset:cash", int(line["amount"]), line["place"])
            self.put("cr", "equity:opening", -int(line["amount"]))

    def home(self, at, row):
        place, item, lot = at["place"], row["item"], row.get("lot")
        if lot:
            self.homes[lot] = place, item
            return [self.key(f"{unit}:{item}", "held:service", place, lot) for unit in ("item", "unpriced")] + [self.key("cr", "asset:plant", place, item, lot)]
        return self.pool(place, item)

    def keep(self, e, item, units, gone, place, fare=0, **amounts):
        self.deals.append({"time": int(e["effectiveMs"]), "name": e["id"], "lot": e["corrects"] or e["id"], "party": e["at"].get("party"), "item": item, "left": units, "blank": gone, "fare": fare,
                           "out": place, "station": self.port(place[0], e["at"].get("place")), "plain": 0, "income": {}, "expense": {}, **amounts})

    def away(self, deal):
        place, *own, party = deal["out"]
        lot = next(filter(None, own), None)
        purse = self.key("cr", "asset:plant", place, deal["item"], lot) if lot else self.key("cr", "asset:stock", "" if self.entity else place, deal["item"], deal["lot"])
        return [*(self.key(f"{unit}:{deal['item']}", "held:away", place, lot or deal["lot"], party) for unit in ("item", "unpriced")), purse]

    def undo(self, e, row, home, spot):
        now, party, named, station = int(e["effectiveMs"]), e["at"].get("party"), row.get("of"), self.port(spot, e["at"].get("place"))
        same = blank = worth = cost = 0
        other = lambda deal: bool(row.get("lot")) and row["lot"] not in deal["out"][1:-1]
        for deal in sorted(self.deals, key=lambda deal: (deal["name"] != named, other(deal), deal["time"], deal["name"])):
            some = min(deal["left"], int(row.get("units", 1)) - same)
            if deal["item"] != row["item"] or not some or deal["name"] != named and not (party and deal["party"] == party and now - WEEK <= deal["time"] <= now):
                continue
            if deal["name"] != named and party in STRANGERS and None not in (deal["station"], station) and deal["station"] != station:
                continue
            part = lambda amount: near(amount, deal["left"], some)
            plain, void, fare, had = part(deal["plain"]), part(deal["blank"]), part(deal["fare"]), cost
            self.fares[home[2]] += fare
            lot = next(filter(None, deal["out"][1:-1]), deal["lot"])
            owed, left = self.key("cr", "liability:borrowed", lot, deal["party"]), [self.key(f"{unit}:{deal['item']}", "out:sold" if deal["sold"] else "out:given", *deal["out"]) for unit in ("item", "unpriced")]
            units, hollow, purse = self.away(deal)
            shifts = [(purse, owed, plain), (units, left[0], some), (hollow, left[1], void)]
            for side, sign in (("income", 1), ("expense", -1)):
                whole = part(deal["plain"] + sum(deal[side].values())) - plain
                parts = rounded(whole, list(deal[side].values())) if deal["sold"] or side == "income" else self.release(deal, deal["left"] - some, whole)
                for (key, held), amount in zip(list(deal[side].items()), parts):
                    self.cells[key] += sign * amount
                    self.undone[key] += sign * amount
                    shifts.append((key, owed, amount) if side == "income" else (purse, key, amount))
                    deal[side][key] = held - amount
                worth, cost = (worth + whole, cost) if side == "income" else (worth, cost + whole)
            self.out(row["item"], -some, -void, "out:sold" if deal["sold"] else "out:given", *deal["out"])
            self.nights += [(deal["time"], now, *shift) for shift in shifts]
            deal.update(left=deal["left"] - some, plain=deal["plain"] - plain, blank=deal["blank"] - void, fare=deal["fare"] - fare)
            same, blank, worth, cost = same + some, blank + void, worth + plain, cost + plain
            self.boards(e, spot, row["item"], some, cost - had)
        self.stow(home, same, blank, cost)
        return same, worth

    def loss(self, cost, units, bids, keeps):
        return max(near(cost, units, len(bids)) - self.worth(bids, keeps), 0) if units else 0

    def release(self, deal, stays, back):
        for *_, mark in deal["bids"][stays:]:
            self.served[mark] -= 1
        deal["bids"] = deal["bids"][:stays]
        given, lost = deal["expense"].values()
        less = min(max(lost - self.loss(given + lost - back, stays, deal["bids"], deal["keeps"]), 0), back)
        return [back - less, less]

    def do_buy(self, e, at, d):
        rows, fee, place, party = [*d.get("goods", []), *d.get("plant", [])], sum(int(line["amount"]) for line in d.get("charges", [])), at["place"], at.get("party")
        total, void, whole, sale = int(d.get("total", rows[0].get("amount", 0))), 0, 1, []
        for g in d.get("give", []):
            spot = g.get("place", place)
            back, word, sent = int(d["back"][0]["amount"]), self.key("cr", "revenue:goods", spot, g["item"], party), self.forth(e, spot, g["item"], int(g["units"]), site=spot)
            rest = int(g["units"]) - sent["units"]
            blank, cost = self.take(spot, g["item"], rest, e=e, site=spot) if rest else (0, 0)
            self.out(g["item"], rest, blank, "out:sold", spot, party)
            void, whole = max((sent["blank"], sent["units"] or 1), (blank, rest or 1), key=lambda row: Fraction(*row))
            total, more = max(sent["cost"] + cost - back, 0), max(back - sent["cost"] - cost, 0)
            gain, income = rounded(more, [sent["units"], rest])
            self.put("cr", "revenue:gain", -gain, spot, g["item"], party)
            self.cells[word] -= income
            self.pay("treasury", -back)
            sale = [(e, g["item"], rest, blank, (spot, party), {"sold": True, "plain": cost, "income": {word: income}, "fare": self.rode})] if more and rest else []
        self.pay("treasury", 0 if "give" in d else total + fee)
        parts, unsaid = self.fair(e, rows, total, "ask", [None] * len(rows)), [None] * len(rows)
        extras = rounded(fee, [paid for paid, _ in parts]) if all(paid for paid, _ in parts) else [more for more, _ in self.fair(e, rows, fee, "ask", unsaid)]
        for row, (paid, blank), extra in zip(rows, parts, extras):
            units, spot, lot = int(row.get("units", 1)), self.shelf(e, row, "to"), row.get("lot")
            home = self.home({"place": spot}, row)
            same, worth = self.undo(e, row, home, spot) if not void else (0, 0)
            spent, empty = near(paid + extra, units, same), blank - near(blank, units, same)
            empty -= -(units - same - empty) * void // whole
            empty = empty if paid or "give" in d else units - same
            self.even(spent, worth, place, row["item"], lot, party)
            if not empty:
                self.note(e, row["item"], units - same, paid + extra - spent, None, lot, self.port(spot, place))
            self.boards(e, spot, row["item"], units - same, paid + extra - spent)
            self.stow(home, units - same, empty, paid + extra - spent)
            self.out(row["item"], same - units, -empty, "in:bought", spot, lot, party)
        for deal in sale:
            self.keep(*deal[:5], **deal[5])

    def do_gain(self, e, at, d):
        for row in [*d.get("goods", []), *d.get("plant", [])]:
            units, spot, party, how = int(row.get("units", 1)), self.shelf(e, row, "to"), at.get("party"), d["how"]
            home = self.home({"place": spot}, row)
            same, worth = self.undo(e, row, home, spot) if how != "mined" else (0, 0)
            giver = self.key("cr", "equity:contributed", party) if how == "contributed" else self.key("cr", "revenue:support", at["place"], row["item"], row.get("lot"), party)
            amount = int(row["amount"]) if row.get("amount") else 0
            self.lend(e, giver, "", worth, worth)
            self.lend(e, giver, row["item"], units - same, amount, row.get("lot"), self.port(spot, at["place"]))
            self.boards(e, spot, row["item"], units - same, amount)
            self.stow(home, units - same, 0 if amount else units - same, amount)
            self.out(row["item"], same - units, 0 if amount else same - units, "in:mined" if how == "mined" else "in:given", spot, row.get("lot"), party)

    def note(self, e, item, units, amount, giver, lot, place):
        if amount and e["at"].get("party"):
            self.came.append({"time": int(e["effectiveMs"]), "name": e["id"], "party": e["at"]["party"], "item": item, "left": units, "amount": amount, "giver": giver, "lot": lot, "place": place})

    def lend(self, e, giver, item, units, amount, lot=None, place=None):
        self.cells[giver] -= amount
        self.note(e, item, units, amount, giver, lot, place)

    def repay(self, e, amount):
        return self.settle(e, self.match(e, None, "", amount, None, True, defaultdict(lambda: [0, 0])))[1]

    def do_collect(self, e, at, d):
        amount = int(d["from"][0]["amount"])
        self.pay("treasury", -amount)
        self.lend(e, self.key("cr", "revenue:support" if d["from"][0]["as"] == "support" else "equity:contributed", at["party"]), "", amount, amount)

    def do_pay(self, e, at, d):
        amount = int(d["from"][0]["amount"])
        self.pay("treasury", amount)
        self.put("cr", "equity:distributed", amount - self.repay(e, amount), at["party"])

    def hand(self, e, left, void, net, word, place, item, lot, party, shelf=None):
        keeps = self.keeps(int(e["effectiveMs"]))
        bids = self.taken(item, left, "bid", int(e["effectiveMs"]), keeps, True) if word == "distributed" else []
        for *_, mark in bids:
            self.served[mark] += 1
        loss = self.loss(net, left, bids, keeps)
        ends = {self.key("cr", "equity:distributed", party) if word == "distributed" else self.key("cr", "expense:aid", place, item, lot, party): net - loss,
                self.key("cr", "expense:impairment:price", place, item, lot, party): loss}
        for key, amount in ends.items():
            self.cells[key] += amount
        self.out(item, left, void, "out:given", shelf or place, lot, party)
        self.keep(e, item, left, void, (shelf or place, lot, party), self.rode if shelf else 0, sold=False, expense=ends, bids=bids, keeps=keeps)

    def do_close(self, e, at, d):
        lot = at["lot"]
        self.stand(lot, e, True)
        home, item = self.homes[lot]
        keys, place = self.home({"place": home}, {"item": item, "lot": lot}), at.get("place") or home
        units, blank, cost = (self.cells.pop(key, 0) for key in keys)
        if not units:
            raise KeyError
        word, spot, sent = d["into"][0]["as"], (place, item, lot, at.get("party")), self.swapped(e, place, item, lot, blank, cost, True)
        if sent:
            return self.handed(e, sent, word, *spot)
        self.hand(e, 1, blank, cost, word, *spot)

    def do_move(self, e, at, d):
        for ship in d.get("plant", []):
            self.stand(ship["lot"], e)
            place, item = self.homes[ship["lot"]]
            left = [self.cells.pop(key, 0) for key in self.home({"place": place}, {"item": item, "lot": ship["lot"]})]
            return self.stow(self.home({"place": d["to"]["place"]}, {"item": item, "lot": ship["lot"]}), *left)
        g = d["goods"][0]
        self.carry(e, g["item"], int(g["units"]), d["from"]["place"], d["to"]["place"])

    def leave(self, e, rows, account, cost_account):
        gone, at = [], e["at"]
        for g in rows:
            spot = self.shelf(e, g, "from")
            gone.append(self.lift(spot, g["item"], int(g["units"]), e=e) if int(g["units"]) else (0, 0, 0))
            self.out(g["item"], int(g["units"]), gone[-1][0], account, spot, at.get("party"))
            self.put("cr", cost_account, gone[-1][1], at["place"], g["item"], at.get("party"))
        return gone

    def do_use(self, e, at, d):
        own = d.get("from", {}).get("lot")
        if own or "to" in d["into"][0]:
            lot, g = own or d["into"][0]["to"], d["goods"][0]
            self.enter(lot)
            blank, cost = self.take(self.homes[lot] if own else self.shelf(e, g, "from"), g["item"], int(g["units"]), own or "", e=None if own else e)
            self.out(g["item"], int(g["units"]), blank, "held:job", self.homes[lot], lot)
            self.put("cr", "asset:wip", cost, self.homes[lot], lot)
            self.lots[lot] += cost
            return self.inside[lot].append((g["item"], int(g["units"]), blank))
        word, g = d["into"][0]["as"], d["goods"][0]
        if word in ("distributed", "aid"):
            spot, shelf = (at["place"], g["item"], None, at.get("party")), self.shelf(e, g, "from")
            sent = self.forth(e, shelf, g["item"], int(g["units"]), True)
            self.handed(e, sent, word, *spot)
            rest = int(g["units"]) - sent["units"]
            return rest and self.hand(e, rest, *self.take(shelf, g["item"], rest, e=e), word, *spot, shelf)
        self.leave(e, d["goods"], "out:used", "expense:fuel")

    def do_lose(self, e, at, d):
        for ship in d.get("plant", []):
            self.stand(ship["lot"], e, True)
            home, item = self.homes[ship["lot"]]
            units, blank, cost = (self.cells.pop(key, 0) for key in self.home({"place": home}, {"item": item, "lot": ship["lot"]}))
            place = home or at.get("place")
            self.out(item, units, blank, "out:lost", place, ship["lot"])
            return self.put("cr", "expense:loss:raid", cost, place, item, ship["lot"])
        self.leave(e, d["goods"], "out:lost", "expense:loss:raid")

    def do_sell(self, e, at, d):
        rows, party = [*d.get("goods", []), *d.get("plant", [])], at.get("party")
        total, dues = int(d.get("total", rows[0].get("amount"))), [int(line["amount"]) for line in d.get("charges", [])]
        self.put("cr", "asset:cash", total, "treasury")
        self.pay("treasury", sum(dues))

        def charge(sent, prices, spots):
            legs = [near(price, int(row.get("units", 1)), one["units"]) for one, price, row in zip(sent, prices, rows)]
            fee = near(sum(dues), total, sum(legs))
            for line, due, less in zip(d.get("charges", []), dues, rounded(fee, dues)):
                self.put("cr", "expense:" + line["as"], due - less, at.get("place"), party)
            for one, leg, less, spot in zip(sent, legs, rounded(fee, legs), spots):
                self.even(one["cost"], leg - less, *spot)
            return legs

        for ship in d.get("plant", []):
            self.stand(ship["lot"], e, True)
            home, item = self.homes[ship["lot"]]
            units, blank, cost = (self.cells.pop(key, 0) for key in self.home({"place": home}, {"item": item, "lot": ship["lot"]}))
            place = home or at.get("place")
            sent = self.swapped(e, place, item, ship["lot"], blank, cost)
            charge([sent or {"units": 0, "cost": 0}], [total], [(place, item, ship["lot"], party)])
            if sent:
                return
            gain, loss = self.key("cr", "revenue:gain", place, item, ship["lot"], party), self.key("cr", "expense:impairment:disposal", place, item, ship["lot"], party)
            self.cells[gain] -= max(total - cost, 0)
            self.cells[loss] += max(cost - total, 0)
            self.out(item, 1, blank, "out:sold", place, ship["lot"], party)
            return self.keep(e, item, 1, blank, (place, ship["lot"], party), sold=True, plain=min(cost, total), income={gain: max(total - cost, 0)}, expense={loss: max(cost - total, 0)})
        prices = [paid for paid, _ in self.fair(e, rows, total, "bid", [None] * len(rows))]
        spots = [self.shelf(e, g, "from") for g in rows]
        sent = [self.forth(e, spot, g["item"], int(g["units"])) for spot, g in zip(spots, rows)]
        legs = charge(sent, prices, [(at["place"], g["item"], party) for g in rows])
        rest = [{**g, "units": int(g["units"]) - one["units"]} for g, one in zip(rows, sent)]
        for spot, g, paid, leg, (blank, cost, fare) in zip(spots, rest, prices, legs, self.leave(e, rest, "out:sold", "expense:goods")):
            word = self.key("cr", "revenue:goods", at["place"], g["item"], party)
            self.cells[word] -= paid - leg
            self.keep(e, g["item"], g["units"], blank, (spot, party), fare, sold=True, income={word: paid - leg},
                      expense={self.key("cr", "expense:goods", at["place"], g["item"], party): cost})

    def do_spend(self, e, at, d):
        amount, line = int(d["by"][0]["amount"]), d["into"][0]
        self.pay("treasury", amount)
        if line.get("to", "").startswith("stray"):
            self.stand(line["to"], e)
            place, item = self.homes[line["to"]]
            self.put("cr", "asset:plant", amount, place, item, line["to"])
        elif "to" in line:
            self.enter(line["to"])
            self.lots[line["to"]] += amount
            self.fed.add(line["to"])
            self.put("cr", "asset:wip", amount, self.homes[line["to"]], line["to"])
        else:
            self.put("cr", "expense:" + line["as"], amount - (self.repay(e, amount) if line["as"] == "aid" else 0), at.get("party"))

    def do_begin(self, e, at, d):
        if "with" in d:
            self.stand(d["with"], e)
        self.lots[at["lot"]], self.homes[at["lot"]] = 0, at["place"]
        g = d["goods"][0]
        self.carry(e, g["item"], int(g["units"]), d["from"]["place"], at["place"], ("", at["lot"]))

    def end(self, lot):
        self.enter(lot)
        self.over.add(lot)
        return self.lots.pop(lot)

    def land(self, e, lot, target, rows):
        spent, costs = self.end(lot), []
        self.put("cr", "asset:wip", -spent, self.homes[lot], lot)
        for row in rows:
            _, _, purse, total = self.pool(self.homes[lot], row["item"], lot)
            costs.append(near(self.cells[purse], total, int(row["units"])) if row["how"] == "landed" else None)
        for row, (paid, blank) in zip(rows, self.fair(e, rows, spent, "bid", costs)):
            units, place = int(row["units"]), row.get("place", target)
            if row["how"] == "landed":
                self.carry(e, row["item"], units, self.homes[lot], place, (lot, ""), paid)
                continue
            self.boards(e, place, row["item"], units, paid)
            blank = blank if lot in self.fed - self.found else units
            self.give(place, row["item"], units, blank, paid)
            self.out(row["item"], -units, -blank, "in:mined", place, lot)

    def do_yield(self, e, at, d):
        if "used" not in d:
            return self.land(e, at["lot"], d["to"]["place"], d["goods"])
        lot, u = at["lot"], d["used"][0]
        spent = self.end(lot)
        unknown, cost = self.take("foundry", u["item"], int(u["units"]), lot)
        self.out(u["item"], int(u["units"]), unknown, "out:spent", "foundry", lot)
        fed = [(u["item"], int(u["units"]), unknown), *self.inside[lot]]
        for item, count, void in self.inside.pop(lot):
            self.out(item, -count, -void, "held:job", "foundry", lot)
            self.out(item, count, void, "out:spent", "foundry", lot)
        whole = lambda kind, at: sum(row[at] for row in fed if row[0] == kind)
        worst = 1 if lot in self.found else max(Fraction(whole(item, 2), whole(item, 1)) for item, *_ in fed)
        self.put("cr", "asset:wip", -spent, "foundry", lot)
        for g, (paid, blank) in zip(d["goods"], self.fair(e, d["goods"], cost + spent, "bid", [None] * len(d["goods"]))):
            units = int(g["units"])
            made = blank - (-(units - blank) * worst // 1)
            self.give("foundry", g["item"], units, made, paid)
            self.out(g["item"], -units, -made, "in:made", "foundry", lot)

    def drift(self, name, place, amount, found):
        if not found:
            self.pay(place, amount)
        else:
            self.put("cr", "asset:cash", amount, place)
        self.put("cr", "equity:unidentified", -amount if found else amount, place)
        self.gaps[name] += amount

    def vary(self, place, item, units, found, lot=""):
        if found:
            self.give(place, item, units, units, 0, lot)
            self.out(item, -units, -units, "in:found", place, lot)
        elif units:
            blank, cost = self.take(place, item, units, lot)
            self.out(item, units, blank, "out:missing", place, lot)
            self.put("cr", "equity:unidentified", cost, place, item, lot)

    def do_gap(self, e, at, d):
        for line in d.get("cash", []):
            self.drift(e["id"], line["place"], int(line["amount"]), d["how"] == "found")
        for g in d.get("goods", []):
            self.vary(at["place"], g["item"], int(g["units"]), d["how"] == "found")

    def do_earn(self, e, at, d):
        line = d["by"][0]
        if self.gaps[line["of"]] < int(line["amount"]):
            raise KeyError
        self.gaps[line["of"]] -= int(line["amount"])
        self.put("cr", "equity:unidentified", int(line["amount"]), line["place"])
        self.put("cr", "revenue:service:berth", -int(line["amount"]))

    def back(self, lot):
        if lot not in self.strays:
            return False
        spent, *held = self.strays.pop(lot)
        for book, gone in zip((self.cells, self.fares), held):
            for key, amount in gone.items():
                book[key] += amount
        self.lots.update({} if spent is None else {lot: spent})
        return True

    def stray(self, lot, spent, *before):
        self.strays[lot] = (spent, *({key: old[key] - new[key] for key in {*old, *new} if old[key] != new[key]} for old, new in zip(before, (self.cells, self.fares))))

    def queue(self, lot, seen):
        if any(seen.values()):
            self.back(lot)
        if lot not in self.lots:
            return
        place, before = self.homes[lot], (self.cells.copy(), self.fares.copy())
        waits = {item: self.cells[self.pool(place, item, lot)[0]] for item in ("ore", "gas")}
        for item, units in (waits if seen.get("plate") == 0 else {item: units for item, units in seen.items() if item != "plate"}).items():
            self.vary(place, item, units if seen.get("plate") == 0 else abs(units - waits[item]), seen.get("plate") != 0 and units > waits[item], lot)
        if seen.get("plate") == 0:
            for item, units, blank in self.inside[lot]:
                self.out(item, -units, -blank, "held:job", place, lot)
                self.out(item, units, blank, "out:missing", place, lot)
            spent = self.lots.pop(lot)
            self.put("cr", "asset:wip", -spent, place, lot)
            self.put("cr", "equity:unidentified", spent, place, "plate", lot)
            self.stray(lot, spent, *before)

    def look(self, lot, seen, spot):
        def berth(place):
            return self.home({"place": place}, {"item": item, "lot": lot})

        if lot not in self.homes:
            if seen:
                self.labels[lot] = spot
                self.label(lot, spot, 1)
                self.out("hauler", -1, -1, "in:found", spot, lot)
            return
        home, item = self.homes[lot]
        if seen and not self.back(lot) and not self.cells.get(berth(home)[0]):
            home = spot or home
            self.stow(berth(home), 1, 1, 0)
            self.out(item, -1, -1, "in:found", home, lot)
        elif seen and spot not in (None, home):
            left = [self.cells.pop(key, 0) for key in berth(home)]
            self.stow(berth(spot), *left)
        elif not seen and spot in (None, home) and self.cells.get(berth(home)[0]):
            before = self.cells.copy(), self.fares.copy()
            _, blank, cost = (self.cells.pop(key, 0) for key in berth(home))
            self.out(item, 1, blank, "out:missing", home, lot)
            self.put("cr", "equity:unidentified", cost, home, item, lot)
            self.stray(lot, None, *before)

    def do_count(self, e, at, d):
        jobs = [g for g in d.get("goods", []) if g.get("lot", "").startswith("job")]
        if jobs and at.get("place") in (None, self.homes.get(jobs[0]["lot"])):
            self.queue(jobs[0]["lot"], {g["item"]: int(g["units"]) for g in jobs if g["units"] is not None})
        for g in d.get("goods", []) if not jobs else []:
            if "lot" in g:
                self.look(g["lot"], g["units"] == "1", at.get("place"))
                continue
            has = self.cells[self.pool(at["place"], g["item"])[0]]
            self.vary(at["place"], g["item"], abs(int(g["units"]) - has), int(g["units"]) > has)
        for line in d.get("cash", []):
            has = self.cells[f"cr asset:cash {line['place']}"]
            self.drift(e["id"], line["place"], abs(int(line["amount"]) - has), int(line["amount"]) > has)


def market(pick, times=40):
    return [{"item": pick.choice(["ore", "gas", "gem", "plate", "slag", "hauler"]), "place": pick.choice(["aurora", "quarry"]), "side": pick.choice(["bid", "ask"]),
             "price": str(pick.randint(0, 400)), "depth": pick.choice([None, str(pick.randint(0, 9)), "50"]), "atMs": str(pick.randint(0, times))} for _ in range(pick.choice([0, 9, 40]))]


def world(pick, size):
    places, items = ["aurora", "quarry", "foundry"], ["ore", "gas"]
    rows, jobs = [event("start", "open", 0, {"balances": [{**CASH, "amount": "20000"}]})], 0
    for index in range(size):
        time = pick.randint(1, 40)
        known = time + pick.choice([0, 0, 0, 1, 2, pick.randint(0, 60)])
        name, place, item, units = f"e{index:03}", pick.choice(places), pick.choice(items), pick.randint(1, 12)
        kind = pick.choice(["buy", "buy", "buy", "gain", "sell", "sell", "move", "use", "lose", "spend", "count", "gap", "job", "haul", "haul"])
        at, amount = {"place": place}, pick.randint(1, 3000)
        bundle = {"goods": [goods(item, units), goods(pick.choice(["gem", "gas", "ore"]), pick.randint(1, 5))], "total": str(amount), "by": [CASH]}
        if kind in ("buy", "sell"):
            at |= pick.choice([{}, {"party": "vega"}, {"party": "vega"}, {"party": "kestrel"}])
        if kind in ("buy", "sell") and pick.random() < 0.3:
            data = bundle
        elif kind == "buy":
            data = {"goods": [goods(item, units, pick.choice([amount] * 9 + [0]))], "by": [CASH], **pick.choice([{}, {}, {"charges": [{"as": "fee", "amount": "40"}]}])}
        elif kind == "gain":
            data = {"how": "mined", "goods": [goods(item, units, None)]}
        elif kind == "sell":
            item = pick.choice(items + ["plate"])
            data = {"goods": [goods(item, units, amount)], "by": [CASH]}
        elif kind == "move":
            data, at = {"goods": [goods(item, units)], "from": {"place": place}, "to": {"place": pick.choice([p for p in places if p != place])}}, {}
        elif kind in ("use", "lose"):
            data = {"goods": [goods(item, units)], **({"into": [{"as": "fuel"}]} if kind == "use" else {"cause": "raid"})}
        elif kind == "spend":
            data, at = {"by": [{**CASH, "amount": str(amount)}], "into": [{"as": "fee"}]}, {}
        elif kind == "count":
            data = pick.choice([{"goods": [goods(item, units)]}, {"cash": [{"place": "treasury", "amount": str(pick.randint(0, 30000))}]}])
        elif kind == "gap":
            data = pick.choice([{"goods": [goods(item, units)]}, {"cash": [{"place": "treasury", "amount": str(amount)}]}])
            data = {"how": pick.choice(["found", "missing"]), **data}
            if "cash" in data and data["how"] == "found" and pick.random() < 0.7:
                share = str(pick.randint(1, amount))
                rows.append(event(name + "x", "earn", time, {"services": [{"as": "berth"}], "by": [{"as": "gap", "of": name, "place": "treasury", "amount": share}]},
                                  {}, known=known + pick.randint(0, 30)))
        else:
            jobs += 1
            lot, end = f"{kind}-{jobs}", time + pick.randint(0, 9)
            rows.append(event(name + "b", "spend", pick.randint(time, end), {"by": [{**CASH, "amount": str(amount)}], "into": [{"to": lot}]}, {}, known=end + pick.randint(0, 40)))
            found = pick.choice([0, 0, pick.randint(1, 5)])
            parts = [units] if units == 1 or pick.random() < 0.6 else [units // 3 + 1, units - units // 3 - 1]
            landed = [goods(item, part, how="landed", **({} if len(parts) == 1 else {"place": pick.choice(places)})) for part in parts if part]
            landed += [goods("gem", found, how="mined")] * bool(found)
            made = [goods("plate", pick.randint(1, 5)), *[goods("slag", found)] * bool(found)]
            done = {"used": [goods(item, units)], "goods": made} if kind == "job" else {"goods": landed, "to": {"place": pick.choice(places)}}
            rows.append(event(name + "c", "yield", end, {**done, "final": True}, {"lot": lot}, known=end + pick.randint(0, 40)))
            data = {"as": "job" if kind == "job" else "run", "goods": [goods(item, units)], "from": {"place": place}}
            kind, at = "begin", {"lot": lot, "place": "foundry" if kind == "job" else place}
        if kind == "buy" and pick.random() < 0.3:
            data = {**data, "charges": [{"as": "fee", "amount": str(pick.randint(1, 99))}]}
        if kind in ("buy", "sell", "spend"):
            haze = pick.random()
            time, data = None if haze < 0.05 else time, {**data, "basis": "uncertain"} if haze > 0.9 else data
        rows.append(event(name, kind, time, data, at if kind != "gap" or "goods" in data else {}, known=known))
        if kind in ("buy", "sell", "spend") and pick.random() < 0.3:
            text = json.dumps({key: value for key, value in data.items() if key != "basis"}).replace(f'"{amount}"', f'"{pick.randint(1, 3000)}"')
            void = pick.random() < 0.3
            rows.append(event(name + "v", "void" if void else kind, time, {} if void else json.loads(text), {} if void else at,
                              known=known + pick.randint(0, 50), revision=2, corrects=name))
    more = random.Random(json.dumps(rows))
    rows = charged(more, rows + relays(more) + favours(more))
    rows += looks(more, rows)
    sea = random.Random(json.dumps(rows))
    rows += charged(sea, voyages(sea))
    fog = random.Random(json.dumps(rows))
    rows += charged(fog, strangers(fog))
    return queues(random.Random(json.dumps(rows)), rows)


def queues(pick, rows):
    ends, told, less = {row["at"]["lot"]: row for row in rows if row["kind"] == "yield"}, [], {}

    def planned(row):
        lot, (load,), start = row["at"]["lot"], row["data"]["goods"], int(row["effectiveMs"])
        item, units, end = load["item"], int(load["units"]), int(ends[lot]["effectiveMs"])

        def add(kind, time, data, at):
            told.append(event(f"{pick.choice('aqy')}{len(told):02}", kind, time, data, at, known=max(time, int(row["admittedMs"])) + pick.choice([0, 0, 3, 30])))

        runs = pick.randint(1, units - 1) if units > 1 and pick.random() < 0.4 else 0
        if runs:
            add("use", pick.randint(start, end), {"goods": [goods(item, runs)], "from": {"lot": lot}}, {"lot": lot})
            less[ends[lot]["id"]] = pick.choice([0, runs, runs])
        for _ in range(pick.choice([1, 1, 2, 3])):
            time, spot = start + pick.choice([0, 0, 1, 2, 5, 9]), pick.choice([None, None, "foundry", "aurora"])
            plates, left = pick.choice([None, 0, 0, pick.randint(1, 6)]), pick.choice([None, 0, pick.randint(0, units)])
            if spot == "aurora" or time >= end:
                plates, left = pick.choice([(0, None), (0, 0), (None, 0)])
            if plates == 0 and left or runs and (left or plates != 0):
                left = None
            seen = [goods(name, count, lot=lot) for name, count in (("plate", plates), (item, left)) if count is not None]
            add("count", time, {"goods": seen or [goods("plate", None, lot=lot)]}, {"place": spot} if spot else {})
        return {**row, "data": {**row["data"], "makes": [goods("plate", pick.randint(1, 5))]}}

    rows = [planned(row) if row["kind"] == "begin" and re.fullmatch(r"job-\d+", row["at"]["lot"]) and pick.random() < 0.6 else row for row in rows]
    fewer = lambda row: {**row, "data": {**row["data"], "used": [{**used, "units": str(int(used["units"]) - less[row["id"]])} for used in row["data"]["used"]]}}
    return [fewer(row) if less.get(row["id"]) else row for row in rows] + told


def looks(pick, rows):
    counts = []
    for row, ship in [(row, ship) for row in rows if row["kind"] in ("buy", "gain") for ship in row["data"].get("plant", [])]:
        for _ in range(pick.choice([0, 1, 2, 4])):
            time, at = int(row["effectiveMs"]) + pick.choice([0, 1, pick.randint(1, 30)]), pick.choice([{}, {"place": pick.choice(["aurora", "quarry", "foundry"])}])
            counts.append(event(f"look-{len(counts):02}", "count", time, {"goods": [goods(ship["item"], pick.choice([0, 0, 1]), lot=ship["lot"])]}, at,
                                known=max(time, int(row["admittedMs"])) + pick.choice([0, 0, 3, 30])))
    return counts


def charged(pick, rows):
    dues = lambda: {"charges": [{"as": word, "amount": str(pick.randint(1, 400))} for word in pick.sample(["fee", "tax"], pick.randint(1, 2))]}
    return [{**row, "data": {**row["data"], **dues()}} if row["kind"] == "sell" and pick.random() < 0.5 else row for row in rows]


PALS, KIN = [(f"pal-{index}a", f"pal-{index}b") for index in range(2)], ["kin-0", "kin-1", *(f"lender-{index}" for index in range(7))]
STRANGERS = ["vega", "kestrel"]
TIES = [{"id": name, "kind": "related"} for name in [*KIN, *(name for pair in PALS for name in pair)]] + [{"id": name, "kind": "independent"} for name in STRANGERS]


def favours(pick):
    rows = []

    def add(kind, time, data, party, sure=True, **at):
        known, name = time + pick.choice([0, 0, 3, 30]), f"{pick.choice('dfsz')}{len(rows):02}"
        rows.append(event(name, kind, time, data, {**at, "party": party}, known=known))
        if not sure and pick.random() < 0.15:
            rows.append(event(name + "v", "void", time, {}, known=known + pick.randint(0, 30), revision=2, corrects=name))

    for index in range(pick.choice([0, 1, 2, 5])):
        time, friend, item, place, units, top = pick.randint(1, 40), pick.choice(KIN[:2]), pick.choice(["ore", "gas", "plate"]), pick.choice(["aurora", "quarry", "foundry"]), pick.randint(1, 12), 3000
        later, some, other = lambda: time + pick.choice([0, 1, pick.randint(1, 30)]), lambda: str(pick.randint(1, top)), pick.choice([friend, friend, "vega"])
        there = lambda: pick.choice([place, place, "aurora", "quarry", "foundry"])
        gift = {"into": [{"as": "aid" if other == "vega" else "distributed"}]}
        returns = {"how": "given" if other == "vega" else "contributed"}
        story = pick.choice(["money", "lent", "gift", "sale", "swap", "ship", "bought", "fleet"])
        if story == "money":
            add("collect", time, {"from": [{"as": "support" if other == "vega" else "contributed", "amount": some()}], "to": [CASH]}, other, False)
        if story == "money" or story == "sale" and pick.random() < 0.5:
            for _ in range(pick.choice([1, 1, 2])):
                paid = {**CASH, "amount": some()}
                if other == "vega":
                    add("spend", later(), {"by": [paid], **gift}, other, False)
                else:
                    add("pay", later(), {"from": [paid], "to": gift["into"]}, other, False)
        if story == "lent":
            lender = f"lender-{index}"
            add("gain", time, {"how": "contributed", "goods": [goods(item, units, pick.randint(1, top))]}, lender, False, place=place)
            for _ in range(pick.choice([1, 2])):
                add("use", later(), {"goods": [goods(item, pick.randint(1, units + 2))], "into": [{"as": "distributed"}]}, lender, False, place=place)
        if story == "gift":
            add("use", time, {"goods": [goods(item, units)], **gift}, other, False, place=place)
        if story == "sale":
            add("sell", time, {"goods": [goods(item, units, some())], "by": [CASH]}, other, False, place=place)
        if story == "swap":
            add("buy", time, {"goods": [goods("gem", 2)], "give": [goods(item, units)], "back": [{**CASH, "amount": some()}]}, other, False, place=place)
        if story in ("gift", "sale", "swap"):
            back = goods(item, pick.randint(1, units + 2), pick.choice([None, None, pick.randint(1, top)]))
            add(*(("gain", later(), {**returns, "goods": [back]}) if back["amount"] is None else ("buy", later(), {"goods": [back], "by": [CASH]})), other, False, place=there())
        if story == "ship":
            ship = lambda letter, **more: {"lot": f"ship-{index}{letter}", **more}
            sold, back, away = later(), later(), later()
            add("buy", time, {"plant": [ship("a", item="hauler", amount=some())], "by": [CASH]}, "kestrel", place=place)
            add("sell", max(time, sold), {"plant": [ship("a", amount=some())], "by": [CASH]}, other)
            if pick.random() < 0.8:
                again = {"plant": [ship("b", item="hauler", amount=pick.choice([None, some()]))]}
                add(*(("gain", max(sold, back), {**returns, **again}) if again["plant"][0]["amount"] is None else ("buy", max(sold, back), {**again, "by": [CASH]})), other, place=there())
                if pick.random() < 0.6:
                    add("close", max(sold, back, away), {"into": [{"as": "distributed"}]}, friend, lot=f"ship-{index}b")
        sellers = pick.sample(["vega", "kestrel", f"lender-{index}" if story == "fleet" else friend], 2)
        gone = lambda party: {"into": [{"as": "aid" if party in STRANGERS else "distributed"}]}
        if story == "bought":
            moment = later()
            for _ in range(pick.choice([1, 2, 3])):
                add("buy", pick.choice([time, moment, later()]), {"goods": [goods(item, units, some())], "by": [CASH]}, pick.choice(sellers), False, place=place)
            for _ in range(pick.choice([1, 2, 3])):
                row, way, party = goods(item, pick.randint(1, units + 2)), pick.choice(["sell", "sell", "use", "swap"]), pick.choice(sellers)
                data = {"sell": {"goods": [{**row, "amount": some()}], "by": [CASH]}, "use": {"goods": [row], **gone(party)},
                        "swap": {"goods": [goods("gem", 2)], "give": [row], "back": [{**CASH, "amount": some()}]}}[way]
                add("buy" if way == "swap" else way, pick.choice([moment, moment, later()]), data, party, False, place=there())
        if story == "fleet":
            hulls = {f"hull-{index}{letter}": pick.choice([time, later()]) for letter in "abc"[:pick.choice([1, 2, 2, 3])]}
            for lot, when in hulls.items():
                giver, price = pick.choice([*sellers, *sellers, "guests"]), pick.choice([None, some(), some(), some()])
                own = giver.startswith("lender") and when == time and pick.random() < 0.5
                ship, how = {"plant": [{"lot": lot, "item": "hauler", "amount": price}]}, "contributed" if giver.startswith("lender") else "given"
                add(*(("buy", when, {**ship, "by": [CASH]}) if price and not own else ("gain", when, {"how": how, **ship})), giver, place=there())
            for lot in pick.sample(sorted(hulls), pick.randint(1, len(hulls))):
                when, party = max(hulls[lot], later()), pick.choice(sellers)
                if pick.random() < 0.6:
                    add("sell", when, {"plant": [{"lot": lot, "amount": some()}], "by": [CASH]}, party)
                else:
                    add("close", when, gone(party), party, lot=lot)
    return rows


def voyages(pick):
    rows = []

    def add(kind, time, data, **at):
        rows.append(event(f"{pick.choice('gmpv')}{len(rows):02}", kind, time, data, {key: value for key, value in at.items() if value}, known=time + pick.choice([0, 0, 0, 3, 30])))

    for index in range(pick.choice([0, 1, 1, 2])):
        time, item, units, holds = pick.randint(1, 25), pick.choice(["ore", "gas", "plate"]), pick.randint(2, 12), pick.choice([SHIPS, SHIPS, [SHIPS[0], "locker-1"]])
        lender, lent = f"lender-{index + 5}", True
        there = lambda: pick.choice(["aurora", "aurora", "quarry", "foundry"])
        for step in range(pick.randint(2, 7)):
            time += pick.choice([0, 0, 1, 1, 2, 5])
            hold, place, shore = pick.choice(holds), there(), pick.choice(["aurora", "aurora", "quarry", "locker-1"])
            port = "aurora" if hold == "locker-1" else pick.choice([place, place, hold])
            row, at = goods(item, pick.randint(1, units)), {"place": port, "party": pick.choice([*STRANGERS, KIN[0]])}
            price, out, into = str(pick.randint(1, 3000)), {"from": {"place": hold}}, {"to": {"place": hold}}
            kind = pick.choice(["buy", "buy", "sell", "sell", "swap", "use", "gift", "mined", "given", "lose", "load", "unload", "over", "run", "run", "run"])
            if kind == "buy":
                add("buy", time, {"goods": [{**row, "amount": price}], "by": [CASH], **into}, **at)
            elif kind == "sell":
                add("sell", time, {"goods": [{**row, "amount": price}], "by": [CASH], **out}, **at)
            elif kind == "swap":
                add("buy", time, {"goods": [goods("gem", 2)], "give": [{**row, "place": hold}], "back": [{**CASH, "amount": price}]}, **at)
            elif kind in ("use", "lose"):
                add(kind, time, {"goods": [row], **out, **({"into": [{"as": "fuel"}]} if kind == "use" else {"cause": "raid"})}, place=port)
            elif kind == "gift":
                at["party"] = pick.choice([at["party"], lender])
                lent = lent and at["party"] != lender
                add("use", time, {"goods": [row], **out, "into": [{"as": "aid" if at["party"] in STRANGERS else "distributed"}]}, **at)
            elif kind == "mined":
                add("gain", time, {"how": "mined", "goods": [{**row, "amount": None}], **into}, place=port)
            elif kind == "given":
                at["party"] = lender if lent else at["party"]
                add("gain", time, {"how": "given" if at["party"] in STRANGERS else "contributed", "goods": [{**row, "amount": price if lent else None}], **into}, **at)
            elif kind in ("load", "unload", "over"):
                ends = {"load": (shore, hold), "unload": (hold, shore), "over": (hold, pick.choice([spot for spot in holds if spot != hold]))}[kind]
                if ends[0] != ends[1]:
                    add("move", time, {"goods": [row], "from": {"place": ends[0]}, "to": {"place": ends[1]}}, place=pick.choice([None, port]) if kind == "over" else None)
            else:
                lot, end = f"haul-v{index}{step}", time + pick.choice([0, 1, 3])
                rows.append(event(f"{lot}-b", "spend", time, {"by": [{**CASH, "amount": str(pick.randint(1, 900))}], "into": [{"to": lot}]}, {}))
                add("begin", time, {"as": "run", "goods": [row], "from": {"place": pick.choice([hold, hold, there()])}}, lot=lot, place=port)
                parts = [goods(item, row["units"], how="landed"), *[goods(item, pick.randint(1, 5), how="mined")] * pick.choice([0, 0, 1])]
                add("yield", end, {"goods": parts, "to": {"place": pick.choice([hold, hold, shore])}, "final": True}, lot=lot, place=pick.choice([None, there(), there()]))
                time = end
    return rows


def strangers(pick):
    rows, by = [], {"by": [CASH]}
    some, spot = lambda: str(pick.randint(1, 3000)), lambda: pick.choice(["aurora", "quarry", "foundry"])

    def add(kind, time, data, void=0.0, late=0, **at):
        name, seen = f"{pick.choice('chtw')}{len(rows):02}", 30 if time is None else time
        known = seen + late + pick.choice([0, 0, 0, 3, 30])
        rows.append(event(name, kind, time, data, {key: value for key, value in at.items() if value}, seen=seen, known=known))
        if pick.random() < void:
            rows.append(event(name + "v", "void", time, {}, seen=seen, known=known + pick.randint(0, 30), revision=2, corrects=name))

    for index in range(pick.choice([0, 0, 1, 2, 3])):
        start, story = pick.randint(1, 25), pick.choice(["ship", "ship", "job", "haul"])
        steps = sorted(start + pick.choice([0, 0, 1, 2, 5, 9]) for _ in range(5))
        if story == "ship":
            lot, came = f"stray-{index}", pick.choice(["never", "never", "some day", "before", "after"])
            ship, party = lambda **more: {"plant": [{"lot": lot, "item": "hauler", **more}]}, lambda: pick.choice([*STRANGERS, KIN[0], KIN[1]])
            ends = [pick.choice(["sell", "sell", "close", "lose"]) for _ in range(pick.choice([0, 1, 1, 2, 3]))]
            if came == "after":
                ends = [*ends, "sell"]
            if came in ("before", "some day"):
                add("buy", steps[0] if came == "before" else None, {**ship(amount=some()), **by}, void=0.2, late=pick.choice([0, 0, 40]), place=spot(), party=party())
            if came != "after" and pick.random() < 0.3:
                add("count", steps[0], {"goods": [goods("hauler", 1, lot=lot)]}, place=spot())
            if not ends or pick.random() < 0.4:
                add("move", steps[1], {**ship(), "to": {"place": spot()}}, place=spot())
            if pick.random() < 0.4:
                add("spend", steps[1], {"by": [{**CASH, "amount": some()}], "into": [{"to": lot}]})
            if pick.random() < 0.3:
                add("begin", steps[2], {"as": "run", "with": lot, "goods": [goods("ore", pick.randint(1, 5))], "from": {"place": spot()}}, lot=f"haul-w{index}", place=spot())
            last = steps[2]
            for step, end in enumerate(ends):
                last, other = last + pick.choice([0, 1, 4] if came != "after" else [1, 4]), party()
                gift = {"into": [{"as": "aid" if other in STRANGERS else "distributed"}]}
                data = {"sell": {**ship(amount=some()), **by}, "close": gift, "lose": {**ship(), "cause": "raid"}}[end]
                add(end, last, data, void=0.2 if step and came != "after" else 0.0, place=spot(), **({"lot": lot, "item": "hauler"} if end == "close" else {}), party=None if end == "lose" else other)
            if came == "after":
                add("buy", last + pick.choice([1, 5]), {**ship(amount=some()), **by}, place=spot(), party=party())
            if pick.random() < 0.3:
                add("count", last + 9, {"goods": [goods("hauler", pick.choice([0, 1]), lot=lot)]}, place=pick.choice([None, spot()]))
            continue
        lot, item, units = f"{story}-u{index}", pick.choice(["ore", "gas"]), pick.randint(1, 9)
        for step in steps[:pick.choice([0, 1, 2])]:
            add("spend", step, {"by": [{**CASH, "amount": some()}], "into": [{"to": lot}]}, void=0.2)
        if story == "job" and pick.random() < 0.6:
            add("use", steps[2], {"goods": [goods(pick.choice(["ore", "gas"]), pick.randint(1, 9))], "into": [{"to": lot}]}, void=0.2, place=spot())
        if pick.random() < 0.3:
            add("begin", steps[0], {"as": "run" if story == "haul" else "job", "goods": [goods(item, units)], "from": {"place": spot()}}, late=40, lot=lot, place="foundry")
        made = [goods("plate", pick.randint(1, 5)), *[goods("slag", pick.randint(1, 5))] * pick.choice([0, 1])]
        landed = [goods(item, units, how="landed"), *[goods("gem", pick.randint(1, 5), how="mined")] * pick.choice([0, 1])]
        done = {"used": [goods(item, units)], "goods": made} if story == "job" else {"goods": landed, "to": {"place": spot()}}
        add("yield", steps[4], {**done, "final": True}, lot=lot, place="foundry" if story == "job" else pick.choice([None, spot()]))
    return rows


def relays(pick):
    rows = []
    for index, (buyer, friend) in enumerate(PALS[:pick.choice([0, 1, 1, 2])]):
        time, item, units = pick.randint(1, 40), pick.choice(["ore", "gas", "plate"]), pick.randint(1, 12)
        known, left = time + pick.choice([0, 3, 30]), units
        trade = lambda name, kind, at, count, party, **more: rows.append(event(f"{name}{index}", kind, at, {
            "goods": [goods(item, count, pick.randint(1, 3000), **more)], "by": [CASH]}, {"place": pick.choice(["aurora", "quarry", "foundry"]), "party": party}, known=max(at, known)))
        trade("relay-s", "sell", time, units, buyer)
        for name in ("relay-t", "relay-r"):
            some = pick.randint(0, left)
            if some:
                known += pick.choice([0, 5])
                trade(name, "buy", time + pick.randint(1, 30), some, pick.choice([buyer, friend]), of=f"relay-s{index}")
                left -= some
    return rows


class Bazaar:
    def __init__(self, pick):
        self.pick, self.rows, self.serial = pick, [event("start", "open", 0, {
            "balances": [{**CASH, "amount": "50000"}, {"as": "receivable", "lot": "old-1", "party": "vega", "amount": "70"}],
            "goods": [goods(item, 600, 600 * price, place=place) for place in ("aurora", "foundry", "quarry") for item, price in (("ore", 9), ("fuel", 21), ("kit", 40))],
            "plant": [{"lot": "tug-1", "item": "tug", "place": "quarry", "amount": "400"}]})], 0

    def add(self, kind, time, data, at=None, solid=False):
        self.serial += 1
        known = time + self.pick.choice([0, 0, 0, 1, 3, self.pick.randint(0, 70)])
        row = event(f"n{self.serial:03}", kind, time, data, at, known=known, evidence=self.pick.random() < 0.8)
        self.rows.append(row)
        if self.pick.random() < 0.06 and not solid and kind not in ("begin", "yield", "close", "buy"):
            self.rows.append(event(row["id"] + "v", "void", time, {}, known=known + self.pick.randint(0, 40), revision=2, corrects=row["id"]))
        return row["id"]

    def name(self, kind):
        self.serial += 1
        return f"{kind}-{self.serial}"

    def some(self, top):
        return str(self.pick.randint(1, top))

    def place(self):
        return self.pick.choice(["aurora", "foundry", "quarry"])

    def order(self, t):
        lot, at = self.name("bid"), {"place": self.place(), "purpose": "stock"}
        self.add("begin", t(), {"as": "bid", "cash": [{"place": "treasury", "amount": "900"}], "committed": "900"}, {"lot": lot, **at})
        self.add("buy", t(), {"goods": [goods("ore", self.pick.randint(1, 30), 380)], "charges": [{"as": "fee", "amount": "8"}],
                              "by": [{"as": "escrow", "amount": "400"}], "back": [CASH | {"amount": "12"}]}, {"lot": lot, "party": "vega"})
        self.add("close", t(), {"cash": [{"place": "treasury"}]}, {"lot": lot})

    def offer(self, t):
        lot, place = self.name("ask"), self.place()
        self.add("begin", t(), {"as": "ask", "goods": [goods("ore", 10)], "from": {"place": place}}, {"lot": lot, "place": place})
        self.add("sell", t(), {"goods": [goods("ore", self.pick.randint(1, 10), self.some(500))], "from": {"lot": lot},
                               "charges": [{"as": "fee", "amount": "1"}], "by": [CASH]}, {"lot": lot, "party": "vega"})
        self.add("close", t(), {"to": {"place": place}}, {"lot": lot})

    def parcel(self, t):
        lot, place = self.name("crate"), self.place()
        self.add("begin", t(), {"as": "parcel", "goods": [goods("kit", 5)], "from": {"place": place}, "cash": [{"place": "treasury", "amount": "80"}]},
                 {"lot": lot, "party": "kestrel"})
        self.add("spend", t(), {"by": [{"as": "escrow", "amount": "80"}], "into": [{"to": lot, "as": "freight"}]}, {"lot": lot}, solid=True)
        units = self.pick.choice([3, 5])
        if units < 5:
            self.add("lose", t(), {"cause": "raid", "goods": [goods("kit", 5 - units)], "from": {"lot": lot}}, {"lot": lot, "place": place}, solid=True)
        self.add("yield", t(), {"goods": [goods("kit", units)], "final": True, "to": {"place": "borealis"}}, {"lot": lot})

    def guest(self, t):
        lot = self.name("custody")
        self.add("begin", t(), {"as": "custody", "goods": [goods("glass", 6)], "exposed": "900"}, {"lot": lot, "place": "borealis", "party": "vega"})
        self.add("amend", t(), {"exposed": self.some(2000)}, {"lot": lot})
        self.add("close", t(), {}, {"lot": lot})

    def look(self, t, item, lot, *others, home=None):
        if self.pick.random() < 0.4:
            rows = [goods(item, self.pick.choice([None, 0, 0, 1, 1]), lot=lot), *(goods(other, self.pick.randint(0, 2), lot=lot) for other in others)]
            self.add("count", t(), {"goods": self.pick.sample(rows, self.pick.randint(1, len(rows)))}, self.pick.choice([{}, {"place": home or self.place()}]))

    def ship(self, t):
        lot, at = self.name("ship"), {"purpose": "haul", "actor": "pilot-1"}
        self.add("buy", t(), {"plant": [{"lot": lot, "item": "hauler", "amount": self.some(3000), "residual": "50",
                                         "life": {"in": "jumps", "units": "20"}}], "by": [CASH]}, {"place": "aurora"})
        self.add("wear", t(), {"units": self.some(6), "into": [{"as": "wear", "weight": "3"}, {"as": "idle", "weight": "2"}]}, {"lot": lot, **at})
        self.add("spend", t(), {"by": [{"as": "payable", "lot": self.name("bill"), "amount": self.some(300)}], "into": [{"to": lot}]}, at)
        self.look(t, "hauler", lot)
        self.add("use", t(), {"goods": [goods("kit", 1)], "from": {"place": "aurora"}, "into": [{"to": lot}]}, at)
        self.look(t, "hauler", lot)
        self.add("amend", t(), {"life": {"in": "jumps", "units": "15"}, "residual": "10"}, {"lot": lot})
        self.look(t, "hauler", lot)
        self.add("wear", t(), {"units": self.some(9), "into": [{"as": "wear"}]}, {"lot": lot, **at})
        self.look(t, "hauler", lot)
        self.add("move", t(), {"plant": [{"lot": lot}], "to": {"place": "borealis"}})
        self.look(t, "hauler", lot)
        end = self.pick.choice(["sell", "lose", "keep"])
        if end == "sell":
            self.add("sell", t(), {"plant": [{"lot": lot, "amount": self.some(3000)}], "by": [CASH]}, {"party": "vega"})
        if end == "lose":
            self.add("lose", t(), {"cause": "raid", "plant": [{"lot": lot}]}, at)
        self.look(t, "hauler", lot)

    def trip(self, t):
        lot, at = self.name("run"), {"purpose": "mine", "actor": "pilot-2"}
        self.add("begin", t(), {"as": "run", "with": "tug-1"}, {"lot": lot, "place": "quarry", **at})
        self.add("use", t(), {"goods": [goods("fuel", self.pick.randint(1, 8))], "from": {"place": "aurora"}}, {"lot": lot, **at})
        self.add("spend", t(), {"by": [{"as": "payable:stipend", "lot": self.name("pay"), "party": "pilot-2", "amount": self.some(90)}],
                                "into": [{"to": lot, "as": "labor"}]}, at)
        self.add("yield", t(), {"goods": [goods("ore", 7), goods("gas", 3)], "left": "4", "to": {"place": "quarry"}}, {"lot": lot, **at})
        self.add("yield", t(), {"goods": [goods("ore", 5)], "final": True, "to": {"place": "quarry"}}, {"lot": lot, **at})

    def queue(self, t, lot, item="plate", *others):
        if self.pick.random() < 0.35:
            some = [self.pick.choice([None, 0, 1, 3]), *(self.pick.choice([None, 0]) for _ in others)]
            rows = [goods(name, units, lot=lot) for name, units in zip((item, *others), some)]
            self.add("count", t(), {"goods": self.pick.sample(rows, len(rows))}, self.pick.choice([{}, {"actor": "pilot-1"}]))

    def job(self, t):
        lot = self.name("job")
        self.add("begin", t(), {"as": "job", "goods": [goods("ore", 16), goods("fuel", 2)], "from": {"place": "foundry"}, "makes": [goods("plate", self.pick.randint(1, 5))], "recipe": "plate-2", "committed": "40"},
                 {"lot": lot, "place": "foundry", "purpose": "plates"})
        self.queue(t, lot, self.pick.choice(["plate", "fuel"]))
        self.add("use", t(), {"goods": [goods("ore", 4)], "from": {"lot": lot}}, {"lot": lot}, solid=True)
        self.queue(t, lot)
        self.add("impair", t(), {"plant": [{"lot": lot, "amount": self.some(9)}], "cause": "price"})
        self.queue(t, lot, "fuel")
        self.add("amend", t(), {"makes": [goods("plate", 3), goods("slag", 2)]}, {"lot": lot}, solid=True)
        self.queue(t, lot, "plate", "slag")
        self.add("yield", t(), {"used": [goods("ore", 6), goods("fuel", 1)], "goods": [goods("plate", 2), goods("slag", 1)], "left": "6"}, {"lot": lot})
        self.queue(t, lot, "plate", "slag")
        self.queue(t, lot, "fuel")
        if self.pick.random() < 0.7:
            self.add("close", t(1), {"to": {"place": "foundry"}, "into": [{"as": "waste", "weight": "1"}, {"as": "idle", "weight": "2"}]}, {"lot": lot})

    def claim(self, t):
        lot, at = self.name("claim"), {"party": "insurer", "purpose": "haul"}
        self.add("lose", t(), {"cause": "raid", "goods": [goods("kit", 2)]}, {"place": self.place(), "purpose": "haul"})
        self.add("begin", t(), {"as": "claim", "claimed": "300", "dueMs": "99"}, {"lot": lot, **at})
        self.add("amend", t(), {"dueMs": "80"}, {"lot": lot, **at}, solid=True)
        self.add("apply", t(), {"from": [{"as": "recovery"}], "to": [{"as": "receivable", "amount": self.some(290), "dueMs": "80"}]}, {"lot": lot, **at})
        self.add("collect", t(), {"from": [{"as": "receivable"}], "to": [CASH | {"amount": self.some(300)}]}, {"lot": lot, **at})

    def deal(self, t):
        lot, at = self.name("deal"), {"party": "vega", "purpose": "water"}
        self.add("begin", t(), {"as": "contract", "promised": "4000", "committed": "500", **self.pick.choice([{}, {"dueMs": "70", "evenly": self.some(500)}])}, {"lot": lot, **at})
        self.add("collect", t(), {"from": [{"as": "unearned"}], "to": [CASH | {"amount": "900"}]}, {"lot": lot, **at})
        self.add("earn", t(), {"services": [{"as": "water", "weight": "2"}, {"as": "berth", "weight": "1"}], "total": "1000",
                               "by": [{"as": "unearned", "amount": "600"}, {"as": "receivable", "dueMs": "70"}]}, {"lot": lot, **at}, solid=True)
        self.add("spend", t(), {"by": [{"as": "payable", "amount": "200"}, {"as": "payable:retained", "amount": "20"}],
                                "into": [{"as": "upkeep", "purpose": "water", "weight": "2"}, {"as": "upkeep", "purpose": "haul", "weight": "1"}]}, {"lot": lot, **at})
        self.add("impair", t(), {"claims": [{"as": "receivable", "amount": "10"}]}, {"lot": lot, **at}, solid=True)
        self.add("apply", t(), {"from": [{"as": "receivable", "amount": "10"}], "to": [{"as": "allowance"}]}, {"lot": lot, **at})

    def loan(self, t):
        lot, at = self.name("loan"), {"party": "bank"}
        grows = lambda: self.pick.choice([{}, {"evenly": self.some(300)}])
        self.add("collect", t(), {"from": [{"as": "borrowed", "lot": lot, "dueMs": "95", **grows()}], "to": [CASH | {"amount": "1000"}]}, at, solid=True)
        self.add("amend", t(), {"pledged": ["tug-1"], "dueMs": "99", **grows()}, {"lot": lot})
        self.add("spend", t(), {"by": [{"as": "interest", "lot": lot, "amount": "20"}], "into": [{"as": "interest"}]}, at)
        self.add("amend", t(), {"pledged": self.pick.choice([[], ["tug-1"]])}, {"lot": lot, **at})
        self.add("pay", t(), {"from": [CASH], "to": [{"as": "interest", "lot": lot, "amount": "20"}, {"as": "borrowed", "lot": lot, "amount": self.pick.choice(["1000", self.some(999)])}]}, at)

    def doubt(self, t):
        when, place, at = t(), self.place(), {"party": "guest-1"}
        gap = self.add("gap", when, {"how": "found", "cash": [{"place": "treasury", "amount": "500"}]}, solid=True)
        self.add("earn", when, {"services": [{"as": "berth"}], "by": [{"as": "gap", "of": gap, "place": "treasury", "amount": self.some(500)}]}, at)
        when = t()
        gone = self.add("gap", when, {"how": "missing", "goods": [goods("kit", 3)]}, {"place": place}, solid=True)
        self.add("use", when, {"goods": [goods("kit", 2, of=gone)], "into": [{"as": "upkeep"}]}, {"place": place})
        self.add("count", t(), {"goods": [goods("fuel", self.pick.choice([None, 0, 550, 700])), goods("kit", 590)]}, {"place": self.place()})
        self.add("count", t(), {"cash": [{"place": "treasury", "amount": self.some(60000)}]})

    def pool(self, t):
        place = self.place()
        self.add("impair", t(), {"goods": [goods("ore", 5, 20)], "cause": "price"}, {"place": place})
        self.add("move", t(), {"goods": [goods("ore", 9)], "from": {"place": place}, "to": {"place": "borealis"},
                               "cash": [{"place": "treasury", "amount": self.some(99), "to": {"place": "wallet:pilot-1"}}]})
        self.add("use", t(), {"goods": [goods("ore", 7)], "into": [{"as": "supplies", "purpose": "water", "weight": "2"}, {"as": "aid", "purpose": "haul", "weight": "1"}]},
                 {"place": "borealis"})
        self.add("spend", t(), {"by": [CASH | {"amount": self.some(99)}], "into": [{"as": "stock", "item": "ore"}]}, {"place": place})

    def effort(self, t):
        at = {"actor": "pilot-1", "purpose": "haul"}
        self.add("work", t(), {"time": [{"as": "work", "amount": self.some(99)}, {"as": "idle", "amount": "5"}], "spent": [{"unit": "tokens", "amount": self.some(999)}]}, at)
        self.add("achieve", t(), {"results": [{"metric": "loads", "amount": "1"}]}, at)

    def swap(self, t):
        place, at = self.place(), {"party": "vega", "purpose": "trade"}
        self.add("gain", t(), {"how": self.pick.choice(["given", "mined"]), "goods": [goods("ore", 40, None)]}, {"place": place}, solid=True)
        self.add("gain", t(), {"how": "contributed", "goods": [goods("ore", 3, 100)]}, {"place": place, "party": "pilot-9"})
        self.add("buy", t(), {"goods": [goods("plate", 7), goods("gas", 3)], "give": [goods("ore", 11), goods("kit", 1)],
                              self.pick.choice(["by", "back"]): [CASH | {"amount": self.some(200)}]}, {"place": place, **at})
        sale = self.add("sell", t(), {"goods": [goods("ore", 9, 700)], "by": [CASH]}, {"place": place, **at}, solid=True)
        self.add("buy", t(1), {"goods": [goods("ore", self.pick.randint(1, 5), self.pick.randint(1, 900), of=sale)], "by": [CASH]}, {"place": "borealis", **at})
        self.add("buy", t(), {"goods": [goods("ore", 4, 311, of=sale)], "by": [CASH]}, {"place": place, **at})

    def night(self, t):
        place, at, cash = self.place(), {"party": self.name("friend")}, lambda: CASH | {"amount": self.some(900)}
        self.add("collect", t(), {"from": [{"as": "contributed"}], "to": [cash()]}, at)
        self.add("gain", t(), {"how": "contributed", "goods": [goods("kit", 6, self.pick.randint(1, 900))]}, {"place": place, **at})
        self.add("pay", t(), {"from": [cash()], "to": [{"as": "distributed"}]}, at)
        self.add("use", t(), {"goods": [goods("kit", self.pick.randint(1, 8))], "into": [{"as": "distributed", "weight": "2"}, {"as": "aid", "weight": "1"}]}, {"place": place, **at})
        self.add("spend", t(), {"by": [cash()], "into": [{"as": "aid", "weight": "1"}, {"as": "fee", "weight": "1"}]}, at)

    def again(self, t):
        lot, place, at, cash = self.name("ship"), self.place(), {"party": self.name("friend")}, lambda: CASH | {"amount": self.some(900)}
        self.add("buy", t(), {"plant": [{"lot": lot, "item": "scout", "amount": self.some(900)}], "by": [CASH]}, {"place": place})
        self.add("move", t(), {"goods": [goods("kit", 3)], "from": {"place": place}, "to": {"lot": lot}}, solid=True)
        self.pick.choice([
            lambda: self.add("sell", t(), {"plant": [{"lot": lot, "amount": self.some(5000)}], "by": [CASH]}, at, solid=True),
            lambda: self.add("buy", t(), {"goods": [goods("gas", 5)], "give": [{"lot": lot}], "back": [cash()]}, {"place": place, **at}),
            lambda: self.add("close", t(), {"into": [{"as": "distributed"}]}, {"lot": lot, **at})])()
        ship, kits = {"lot": self.pick.choice([lot, lot + "b"]), "item": "scout"}, goods("kit", self.pick.randint(1, 4))
        self.pick.choice([
            lambda: self.add("buy", t(1), {"plant": [{**ship, "weight": self.some(900)}], "goods": [kits], "total": self.some(5000), "charges": [{"as": "fee", "amount": self.some(9)}], "by": [CASH]}, {"place": place, **at}),
            lambda: self.add("gain", t(1), {"how": "contributed", "plant": [{**ship, "amount": None}], "goods": [{**kits, "amount": None}]}, {"place": place, **at}, solid=True),
            lambda: self.add("gain", t(1), {"how": "given", "plant": [{**ship, "amount": None}]}, {"place": place, **at}, solid=True)])()
        if self.pick.random() < 0.5:
            self.add("close", t(1), {"into": [{"as": "distributed"}]}, {"lot": ship["lot"], **at})

    def permit(self, t):
        first, second, at = self.name("permit"), self.name("permit"), {"item": "dock", "party": self.name("friend")}
        paid = lambda: {"as": "right", "cash": [{"place": "treasury", "amount": self.some(900)}]}
        self.add("begin", t(), paid(), {"lot": first, "item": "dock", "party": "guild"})
        self.add("spend", t(), {"by": [{"as": "payable", "lot": self.name("bill"), "amount": self.some(60)}], "into": [{"to": first}]}, solid=True)
        self.add("sell", t(), {"plant": [{"lot": first, "amount": self.some(1500)}], "by": [CASH]}, {"party": at["party"]}, solid=True)
        self.add("begin", t(1), self.pick.choice([paid(), {"as": "right", "life": {"in": "days", "units": "30"}}]), {"lot": self.pick.choice([first, second]), **at})

    def wreck(self, t):
        gone = self.add("lose", t(), {"cause": "raid", "goods": [goods("kit", 4), goods("ore", 9)]}, {"place": self.place(), "purpose": "haul"}, solid=True)
        self.add("gain", t(), {"how": "recovered", "goods": [goods("ore", self.pick.randint(1, 4), of=gone), goods("kit", 2, of=gone)]}, {"place": self.place()})
        self.add("gain", t(), {"how": "recovered", "goods": [goods("ore", 5, of=gone)]}, {"place": self.place()})

    def outfit(self, t):
        lot, place = self.name("ship"), self.place()
        self.add("buy", t(), {"plant": [{"lot": lot, "item": "scout", "amount": self.some(900)}], "by": [CASH]}, {"place": place})
        self.add("move", t(), {"goods": [goods("kit", 3), goods("ore", 2)], "from": {"place": place}, "to": {"lot": lot}}, solid=True)
        self.add("move", t(), {"goods": [goods("kit", 1)], "from": {"lot": lot}, "to": {"place": place}})
        self.add("count", t(), {"goods": [goods("ore", self.pick.randint(0, 3), lot=lot), goods("scout", 1, lot=lot)]})
        self.look(t, "scout", lot, "ore", "kit")
        self.pick.choice([
            lambda: self.add("sell", t(1), {"plant": [{"lot": lot, "amount": self.some(2000)}], "by": [CASH]}, {"party": "vega"}),
            lambda: self.add("lose", t(1), {"cause": "raid", "plant": [{"lot": lot}]}),
            lambda: self.add("close", t(1), {"to": {"place": place}}, {"lot": lot}),
            lambda: self.add("close", t(1), {"into": [{"as": "disposal", "weight": "2"}, {"as": "distributed", "weight": "1", "party": "holder-1"}]}, {"lot": lot}),
            lambda: self.add("yield", t(1), {"goods": [goods("steel", 5)], "into": [{"as": "disposal", "weight": self.some(500)}], "final": True}, {"lot": lot}),
            lambda: self.add("buy", t(1), {"goods": [goods("gas", 5)], "give": [{"lot": lot}], "back": [CASH | {"amount": self.some(900)}]}, {"place": place}),
            lambda: None])()

    def drone(self, t):
        lot, place = self.name("drone"), self.place()
        self.add("begin", t(), {"as": "plant", "goods": [goods("kit", 1)], "from": {"place": place}, "life": {"in": "hours", "units": "9"}}, {"lot": lot, "place": place})
        self.add("wear", t(), {"units": self.some(5), "into": [{"as": "wear"}]}, {"lot": lot})
        self.add("wear", t(), {"units": self.some(5), "into": [{"as": "wear"}]}, {"lot": lot})
        self.add("close", t(), {"to": {"place": self.place()}}, {"lot": lot})

    def search(self, t):
        lot = self.name("trip")
        self.add("begin", t(), {"as": "run"}, {"lot": lot, "place": "aurora", "purpose": "search"})
        self.add("use", t(), {"goods": [goods("fuel", 3)], "from": {"place": "aurora"}, "into": [{"to": lot, "as": "fuel"}]}, solid=True)
        self.add("spend", t(), {"by": [CASH | {"amount": self.some(99)}], "into": [{"to": lot, "as": "supplies"}]})
        found = {"how": "given", "goods": [self.pick.choice([goods("glass", 2), goods("glass", 2, None)])], "to": {"place": "aurora"}}
        if self.pick.random() < 0.5:
            self.add("yield", t(), {**found, "into": [{"as": "kind", "weight": self.some(300)}], "final": True}, {"lot": lot})
        else:
            self.add("yield", t(), {**found, "left": "4"}, {"lot": lot})
            self.add("close", t(), {"into": [{"as": "kind"}]}, {"lot": lot})

    def lease(self, t):
        lot, at = self.name("permit"), {"place": self.place(), "party": "guild", "purpose": "water"}
        self.add("begin", t(), {"as": self.pick.choice(["right", "prepaid"]), "cash": [{"place": "treasury", "amount": self.some(900)}],
                                "life": {"in": "days", "units": "30"}}, {"lot": lot, **at})
        self.look(t, "permit", lot, home=at["place"])
        self.add("wear", t(), {"units": self.some(12), "into": [{"as": "upkeep"}]}, {"lot": lot})
        self.look(t, "permit", lot, home=at["place"])
        self.add("spend", t(), {"by": [{"as": "payable", "lot": self.name("bill"), "amount": self.some(60)}]}, {"lot": lot}, solid=True)
        self.add("amend", t(), {"life": {"in": "days", "units": "15"}}, {"lot": lot})
        self.add("wear", t(), {"units": self.some(20), "into": [{"as": "premium"}]}, {"lot": lot})
        self.add("use", t(), {"goods": [goods("kit", 1)], "into": [{"as": "labor"}]}, at)
        if self.pick.random() < 0.6:
            self.add("close", t(), {"into": [{"as": "other"}]}, {"lot": lot})

    def haze(self, t):
        for time in (None, t()):
            known, sale = t() + 60, {"goods": [goods("ore", self.pick.randint(1, 30), 500)], "by": [CASH]}
            row = event(self.name("maybe"), "sell", time, {**sale, "basis": "asserted" if time is None else "uncertain"}, {"place": self.place()}, known=known)
            self.rows.append(row)
            if self.pick.random() < 0.6:
                later = {"revision": 2, "corrects": row["id"], "known": known + self.pick.randint(0, 30)}
                sure = self.pick.random() < 0.5
                self.rows.append(event(row["id"] + "b", "sell" if sure else "void", time, sale if sure else {}, row["at"], **later))

    def fog(self, t):
        ship, job, place, there = self.name("hulk"), self.name("works"), self.place(), self.place()
        hulk = lambda **more: {"plant": [{"lot": ship, "item": "scout", **more}]}
        self.pick.choice([
            lambda: self.add("wear", t(), {"units": self.some(9), "into": [{"as": "wear"}]}, {"lot": ship, "item": "scout", "purpose": "haul"}),
            lambda: self.add("begin", t(), {"as": "run", "with": ship}, {"lot": self.name("run"), "place": place}),
            lambda: self.add("move", t(), {**hulk(), "to": {"place": there}}, {"place": place}),
            lambda: self.add("count", t(), {"goods": [goods("scout", 1, lot=ship)]}, {"place": place})])()
        self.add("move", t(), {"goods": [goods("kit", 2)], "from": {"place": place}, "to": {"lot": ship}}, solid=True)
        self.look(t, "scout", ship)
        self.add("spend", t(), {"by": [{"as": "payable", "lot": self.name("bill"), "amount": self.some(300)}], "into": [{"to": ship}]})
        self.add("sell", t(1), {**hulk(amount=self.some(2000)), "by": [CASH]}, {"party": "vega"}, solid=True)
        if self.pick.random() < 0.4:
            self.add("sell", t(1), {**hulk(amount=self.some(2000)), "by": [CASH]}, {"party": "kestrel"}, solid=True)
        if self.pick.random() < 0.3:
            known = t() + self.pick.choice([0, 5, 60])
            self.rows.append(event(self.name("lost"), "buy", None, {**hulk(amount=self.some(900)), "by": [CASH]}, {"place": place, "party": "kestrel"}, seen=known, known=known))
        at, start, bill = {"lot": job, "place": place, "purpose": "plates"}, t(), {"by": [CASH | {"amount": self.some(99)}], "into": [{"to": job, "as": "labor"}]}
        self.add("spend", t(), bill)
        self.add("use", t(), {"goods": [goods("ore", 4)], "from": {"place": there}, "into": [{"to": job}]})
        self.add("amend", t(), {"makes": [goods("plate", 5)]}, at, solid=True)
        self.queue(t, job)
        self.add("yield", t(), {"goods": [goods("plate", 3)], "left": "2", "to": {"place": place}}, at)
        self.queue(t, job)
        self.add("yield", t(1), {"goods": [goods("plate", 2)], "final": True, "to": {"place": place}}, at)
        if self.pick.random() < 0.3:
            self.add("begin", start, {"as": "job"}, at)
        if self.pick.random() < 0.3:
            known = t() + 30
            self.rows.append(event(self.name("lost"), "spend", None, bill, seen=known, known=known))

    def raw(self, t):
        place, friend = self.place(), {"account": "equity:contributed", "party": "pilot-9"}
        move = lambda unit, top, start, end: {"unit": unit, "amount": self.some(top), "from": start, "to": end}
        self.add("post", t(), {"moves": [move("share:common", 90, {"account": "holder:outstanding", "lot": "common"}, {"account": "holder:register", "lot": "common", "party": "vega"})]})
        self.add("post", t(), {"moves": [move("cr", 900, friend, {"account": "asset:cash", "place": "treasury"}), move("cr", 300, friend, {"account": "asset:stock", "item": "ore"}),
                                         move("item:ore", 20, {"account": "in:given"}, {"account": "held:free"})]}, {"place": place})
        self.add("use", t(), {"goods": [goods("ore", 6)], "into": [{"as": "supplies"}]}, {"place": place})

    def tell(self, size):
        stories = [self.order, self.offer, self.parcel, self.guest, self.ship, self.trip, self.job, self.claim, self.deal, self.loan, self.doubt, self.pool, self.effort,
                   self.swap, self.night, self.again, self.permit, self.wreck, self.outfit, self.drone, self.search, self.lease, self.haze, self.raw]
        for _ in range(size):
            clock = [self.pick.randint(1, 30)]

            def later(least=0):
                clock[0] += max(least, self.pick.choice([0, 0, 1, 2, 5]))
                return clock[0]
            self.pick.choice(stories)(later)
        if self.pick.random() < 0.4:
            clock[0] = self.pick.randint(1, 30)
            self.fog(later)
        return self.rows


def presents(pick):
    spots, rows = ["aurora", "quarry", "foundry"], [event("start", "open", 0, {"balances": [{**CASH, "amount": "20000"}]})]
    for place in spots:
        shelf = [goods("plate", 60, pick.randint(1, 20000)), goods("gas", 60, 600)]
        rows.append(event(f"own-{place}", "gain", 1, {"how": "contributed", "goods": shelf}, {"place": place, "party": "kin-1"}))
    for index in range(pick.randint(4, 14)):
        time, place, name = pick.randint(1, 12), pick.choice(spots), f"{pick.choice('gsz')}{index:02}"
        known = time + pick.choice([0, 0, 3, 30])
        if pick.random() < 0.5:
            rows.append(event(name, "sell", time, {"goods": [goods("gas", pick.randint(1, 5), pick.randint(1, 3000))], "by": [CASH]}, {"place": place, "party": "vega"}, known=known))
        else:
            rows.append(event(name, "use", time, {"goods": [goods("plate", pick.randint(1, 9))], "into": [{"as": "distributed"}]}, {"place": place, "party": "kin-0"}, known=known))
        if pick.random() < 0.15:
            rows.append(event(name + "v", "void", time, {}, known=known + pick.randint(0, 30), revision=2, corrects=name))
    return charged(pick, rows), [quote("plate", pick.randint(1, 400), pick.randint(0, 9), pick.randint(0, 12), place=pick.choice(spots)) for _ in range(12)]


def slower(rows, factor):
    clocks = ("effectiveMs", "observedMs", "admittedMs", "atMs")
    return [{**row, **{clock: row[clock] and str(int(row[clock]) * factor) for clock in clocks if clock in row}} for row in rows]


def standing(rows):
    replaced = {row["corrects"] for row in rows}
    sure = lambda row: row["effectiveMs"] is not None and row["data"].get("basis") != "uncertain"
    return [row for row in rows if row["id"] not in replaced and row["kind"] != "void" and sure(row)]


def gross(entries):
    total, side = defaultdict(int), open_items(entries)
    index = {entry["id"]: entry for entry in entries}
    for key, (way, amount) in side.items():
        entry, at = index[key.rsplit(":", 1)[0]], int(key.rsplit(":", 1)[1])
        move = entry["moves"][at]
        total[way, cell(entry, move["to"] if way == "missing" else move["from"])] += amount
    return dict(total)


class Random(Case):
    shaped = False

    def known(self, rows, until):
        return [row for row in rows if int(row["admittedMs"]) <= until]

    def money_and_goods(self, text, night=None):
        entries = [json.loads(row) for row in text.splitlines()]
        entries = [entry for entry in dated(entries) if night is None or int(entry["effectiveMs"]) <= night]
        cells = {k: v for k, v in balances(entries).items() if k.startswith(("cr ", "item:", "unpriced:")) and " memo:" not in k}
        self.assertEqual(hollow(cells), [], "more units lack a price than there are")
        return cells

    def agree(self, seed, pools, rows, quotes, night):
        with self.subTest(seed=seed, pools=pools):
            text, books = self.raw(rows, pools=pools, quotes=quotes, parties=TIES, places=SPOTS), Oracle(pools == "entity", quotes)
            self.assertEqual(self.money_and_goods(text), books.run(standing(rows)))
            for night in (night, *sorted({start for start, *_ in books.nights})[:3]):
                past = Oracle(pools == "entity", quotes)
                past.run([row for row in standing(rows) if int(row["effectiveMs"]) <= night])
                for start, end, more, less, amount in books.nights:
                    if start <= night < end:
                        past.cells[more] += amount
                        past.cells[less] -= amount
                self.assertEqual(self.money_and_goods(text, night), {key: amount for key, amount in past.cells.items() if amount})

    def test_random_worlds_agree_with_the_second_books(self):
        for seed in range(200):
            pick = random.Random(seed)
            pools = pick.choice(["place", "entity"])
            factor, size = pick.choice([1, WEEK // 9]), pick.randint(3, 40)
            rows, quotes = slower(world(pick, size), factor), slower(market(pick), factor)
            self.agree(seed, pools, rows, quotes, pick.randint(1, 40) * factor)

    def test_random_gifts_agree_with_the_second_books(self):
        for seed in range(150):
            pick = random.Random(9000 + seed)
            self.agree(seed, pick.choice(["place", "entity"]), *presents(pick), pick.randint(1, 12))

    def test_prior_plus_appended_equals_a_fresh_replay(self):
        for seed in range(240):
            pick = random.Random(1000 + seed)
            pools = pick.choice(["place", "entity"])
            rows, quotes = (slower(some, factor) for factor in [pick.choice([1, WEEK // 9])] for some in (world(pick, pick.randint(3, 40)), market(pick)))
            rules = {"pools": pools, "quotes": quotes, "parties": TIES, "places": SPOTS}
            with self.subTest(seed=seed, pools=pools):
                full = self.book(rows, **rules)
                text = lines(full).replace(" ", "")
                moments = sorted({int(row["admittedMs"]) for row in rows})
                works = lambda until: self.run_book(self.known(rows, until), **rules).returncode == 0
                until = next(filter(works, pick.sample(moments[1:], len(moments) - 1)), moments[-1])
                first = self.raw(self.known(rows, until), **rules)
                self.assertEqual(self.money_and_goods(first), Oracle(pools == "entity", quotes).run(standing(self.known(rows, until))))
                self.assertEqual(first + self.raw(rows, prior=first, **rules), text)
                at_once = [{**row, "admittedMs": str(moments[-1])} for row in rows]
                pick.shuffle(at_once)
                fresh = self.book(at_once, **rules)
                self.assertEqual(balances(fresh), balances(full))
                self.assertEqual(gross(fresh), gross(full))

    def shown(self, rows, **rules):
        asked = 0
        while (done := self.run_book(rows, **rules)).returncode:
            bare = re.fullmatch(r"GAIAP: (\S+): .*[Nn]ame a receipt in evidence\n", done.stderr)
            self.assertTrue(bare, done.stderr)
            self.assertEqual([row["evidence"] for row in rows if row["id"] == bare[1]], [[]])
            rows, asked = [{**row, "evidence": [f"receipt-{bare[1]}"]} if row["id"] == bare[1] else row for row in rows], asked + 1
        return rows, asked

    def test_every_kind_replays_to_the_same_books(self):
        seen, tried, bare = set(), 0, 0
        for seed in range(150):
            pick = random.Random(7000 + seed)
            rules = {"pools": pick.choice(["place", "entity"]), "quotes": [*market(pick), *(quote("scout", pick.randint(1, 900)), quote("kit", pick.randint(1, 90), 4))[:pick.randint(0, 2)]]}
            rows = Bazaar(pick).tell(pick.randint(1, 9))
            with self.subTest(seed=seed, pools=rules["pools"]):
                rows, asked = self.shown(rows, **rules)
                full, bare = self.book(rows, **rules), bare + asked
                text = lines(full).replace(" ", "")
                seen |= {row["kind"] for row in rows}
                for entry in full:
                    if entry["evidence"] or entry["revision"] > 1: continue
                    self.assertEqual([move for move in entry["moves"] if move["clears"]], [])
                moments = sorted({int(row["admittedMs"]) for row in rows})
                for until in pick.sample(moments, min(3, len(moments))):
                    first = self.run_book(self.known(rows, until), **rules)
                    if first.returncode == 0:
                        self.assertEqual(first.stdout + self.raw(rows, prior=first.stdout, **rules), text)
                        tried += 1
                at_once = [{**row, "admittedMs": str(moments[-1])} for row in rows]
                pick.shuffle(at_once)
                fresh = self.book(at_once, **rules)
                self.assertEqual(balances(fresh), balances(full))
                self.assertEqual(gross(fresh), gross(full))
        self.assertGreater(tried, 200)
        self.assertGreater(bare, 20)
        self.assertEqual(seen, set(KINDS))

    def chains(self, text):
        first, sums = {}, defaultdict(lambda: defaultdict(int))
        for entry in map(json.loads, text.splitlines()):
            root = first[entry["id"]] = first.get(entry["corrects"], entry["id"])
            for move in entry["moves"]:
                for end, amount in ((move["from"], -int(move["amount"])), (move["to"], int(move["amount"]))):
                    sums[root][cell(entry, end), move["unit"], move["basis"]] += amount
        return first, {root: {key: amount for key, amount in some.items() if amount} for root, some in sums.items()}

    def test_a_correction_names_an_event_that_caused_it(self):
        named, others = 0, 0
        for seed in range(80):
            pick = random.Random(7000 + seed)
            rules = {"pools": pick.choice(["place", "entity"]), "quotes": market(pick)}
            rows = self.shown(Bazaar(pick).tell(pick.randint(1, 9)), **rules)[0]
            told, fixes = {row["id"] for row in rows}, defaultdict(list)
            for entry in self.book(rows, **rules):
                if entry["id"] not in told: fixes[int(entry["admittedMs"])].append(entry)
            for moment, entries in fixes.items():
                known = self.known(rows, moment)
                new = {row["id"]: row for row in known if int(row["admittedMs"]) == moment}
                now = self.run_book(known, **rules)
                if now.returncode: continue
                first, whole = self.chains(now.stdout)
                trials = {name: self.run_book([other for other in known if other is not row], **rules) for name, row in new.items()}
                parts = {name: self.chains(trial.stdout)[1] for name, trial in trials.items() if trial.returncode == 0}
                receipts = {receipt: name for name, row in new.items() for receipt in row["evidence"]}
                for entry in entries:
                    with self.subTest(seed=seed, entry=entry["id"]):
                        root, names = first[entry["id"]], {receipts.get(name, name) for name in entry["evidence"]}
                        causes = {name for name, part in parts.items() if part.get(root) != whole.get(root)}
                        self.assertLessEqual(names, set(new))
                        self.assertTrue(names or not all(new[name]["evidence"] for name in causes))
                        if len(parts) < len(new) or not causes or not names: continue
                        self.assertTrue(names & causes, (names, causes))
                        named, others = named + len(names), others + len(names - causes)
        self.assertGreater(named, 200)
        self.assertLess(others * 10, named)


if __name__ == "__main__":
    BINARY = str(Path(sys.argv.pop(1)).resolve())
    unittest.main()
