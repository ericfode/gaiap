"""Send the minimum cases and the report examples of the standard through book, close and flows. A difference passes only while its row in docs/gaps.md still needs code."""

import json
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
STANDARD = (ROOT / "STANDARD.md").read_text()
REGISTER = (ROOT / "docs/gaps.md").read_text()
HOUR = 3_600_000
DAY = 24 * HOUR
CASH = {"as": "cash", "place": "treasury"}
PARTIES = {"lantern": "self", "pilot-1": "member", "pilot-2": "member", "pilot-5": "related", "vega": "independent", "kestrel": "independent",
           "insurer": "authority", "reserve": "autonomous", "yard": "autonomous"}


def section(number):
    return re.search(rf"^#+ {number} · .*?(?=^#{{2,3}} )", STANDARD, re.M | re.S)[0]


def needs_code(row):
    return "needs code" in re.search(rf"^\| {row} \|.*$", REGISTER, re.M)[0]


def cr(amount):
    whole, _, part = str(amount).partition(".")
    return int(whole) * 100 + int((part + "00")[:2])


def policy(**rest):
    entity, days = rest.pop("entity", "lantern"), rest.pop("days", 7)
    return {"format": "gaiap-policy/1", "entity": entity, "period": {"fromMs": "0", "toMs": str(days * DAY), "knownByMs": str((days + 1) * DAY)}, "prior": None,
            "pools": "place", "materiality": str(cr(1)), "purposes": [], "places": [], "parties": [{"id": name, "kind": kind} for name, kind in PARTIES.items()],
            "uses": [], "quotes": [], "baseline": None, "public": None, **rest}


def purpose(name, level, aim, **goals):
    return {"id": name, "parent": None, "title": name, "level": level, "aim": aim, "goals": [{"metric": metric, "amount": str(amount)} for metric, amount in goals.items()],
            "revisions": [{"revision": 1, "effectiveMs": "0", "admittedMs": "0", "status": "active", "officer": "pilot-2", "authority": "vote-1", "ceiling": str(cr(100))}]}


def place(name, parent=None):
    return {"id": name, "parent": parent, "kind": "place"}


def quote(item, side, price, depth, time, place="aurora"):
    return {"item": item, "place": place, "side": side, "price": str(cr(price)), "depth": str(depth), "atMs": str(time)}


def event(name, kind, time, data, known=None, corrects=None, revision=1, entity="lantern", **at):
    return {"format": "gaiap-event/1", "entity": entity, "source": "worked", "epoch": "s1", "id": name, "kind": kind, "effectiveMs": str(time), "observedMs": str(time),
            "admittedMs": str(time if known is None else known), "revision": revision, "corrects": corrects, "evidence": [f"receipt-{name}"], "at": at,
            "data": {key: value for key, value in data.items() if value != []}}


def goods(item, units, amount=False, **rest):
    line = {"item": item, "units": str(units), **rest}
    return line if amount is False else {**line, "amount": None if amount is None else str(cr(amount))}


def line(word, amount, **rest):
    return {"as": word, "amount": str(cr(amount)), **rest}


def cash(amount):
    return line("cash", amount, place="treasury")


def begins(amount, *stock, **rest):
    return event("start", "open", 0, {"balances": [cash(amount)], "goods": list(stock)}, **rest)


def buy(name, time, item, units, amount, **at):
    return event(name, "buy", time, {"goods": [goods(item, units, amount)], "by": [CASH]}, **{"place": "aurora", "party": "kestrel", **at})


def sell(name, time, item, units, amount, *charges, **at):
    return event(name, "sell", time, {"goods": [goods(item, units, amount)], "charges": list(charges), "by": [CASH]}, **{"place": "aurora", "party": "vega", **at})


def use(name, time, item, units, word, place="aurora", **at):
    return event(name, "use", time, {"goods": [goods(item, units)], "from": {"place": place}, "into": [{"as": word}]}, place=place, **at)


def fuel(name, time, units, lot, **at):
    return event(name, "use", time, {"goods": [goods("fuel", units)], "from": {"place": "aurora"}, "into": [{"to": lot, "as": "fuel"}]}, **at)


def earn(name, time, amount, **at):
    return event(name, "earn", time, {"services": [{"as": "water"}], "by": [cash(amount)]}, **{"place": "aurora", "party": "vega", **at})


def spend(name, time, word, amount, **at):
    return event(name, "spend", time, {"by": [CASH], "into": [line(word, amount)]}, **at)


def count(name, time, amount):
    return event(name, "count", time, {"cash": [{"place": "treasury", "amount": str(cr(amount))}]})


def fleet(time, **found):
    return event("fleet", "count", time, {"goods": [{"item": "hauler", "units": units, "lot": f"ship-{name}"} for name, units in found.items()]}, place="aurora")


def on_the_list(lot, item, units=1, place="aurora"):
    return event(f"seen-{lot}", "count", 7 * DAY, {"goods": [{"item": item, "units": str(units), "lot": lot}]}, place=place)


def begin(name, time, kind, lot, place, *stock, **at):
    return event(name, "begin", time, {"as": kind, "goods": list(stock), "from": {"place": place}}, lot=lot, place=place, **at)


def lands(name, time, lot, place, *stock, **at):
    return event(name, "yield", time, {"goods": list(stock), "final": True, "to": {"place": place}}, lot=lot, **at)


def result(name, time, metric, amount):
    return event(f"{name}-{metric}", "achieve", time, {"results": [{"metric": metric, "amount": str(amount)}]}, purpose=name)


def hours(name, time, purpose=None, **amounts):
    at = {"purpose": purpose} if purpose else {}
    return event(name, "work", time, {"time": [{"as": word, "amount": str(amount * HOUR)} for word, amount in amounts.items()]}, actor="pilot-1", **at)


def inside(lot, item, units):
    return event(f"look-{lot}", "count", 7 * DAY, {"goods": [goods(item, units, lot=lot)]})


def shelf(when=7 * DAY, **goods):
    return event("shelf", "count", when, {"goods": [{"item": item, "units": str(units)} for item, units in goods.items()]}, place="aurora")


def week(draw):
    stock, rows = {"plate": 0, "crate": 0}, [begins(5000)]
    for number, hour in enumerate(sorted(draw.sample(range(1, 7 * 24), draw.randint(2, 7)))):
        name, time, item, amount = f"e{number}", hour * HOUR, draw.choice(("plate", "crate")), draw.randint(1, 90)
        work, held = {"purpose": "shop" if item == "plate" else "order-1"}, stock[item]
        kind = draw.choice(("buy", "buy", "sell", "sell", "sell", "spend", "support", "work"))
        if kind == "buy" or kind == "sell" and not held:
            stock[item] += 10
            row = buy(name, time, item, 10, amount, party=draw.choice(("kestrel", "kestrel", "pilot-6")), **work)
        elif kind == "sell":
            units = draw.randint(1, held)
            stock[item] -= units
            row = sell(name, time, item, units, amount, party=draw.choice(("vega", "vega", "pilot-5", "stranger-1")), **work)
        elif kind == "spend":
            row = spend(name, time, "upkeep", amount, **work)
        elif kind == "support":
            row = event(name, "collect", time, {"from": [line("support", amount)], "to": [CASH]}, party="vega", **work)
        else:
            row = hours(name, time, work["purpose"], work=1)
        known = row["at"].get("party") not in ("pilot-5", "pilot-6", "stranger-1")
        rows.append({**row, "evidence": []} if known and draw.random() < 0.2 else row)
    return rows + ([shelf(**stock)] if draw.random() < 0.5 else [])


ANSWERS = {"yes": "pays", "no": "costs"}


class Books(unittest.TestCase):
    maxDiff = None

    def close(self, *rows, **choices):
        self.state(*rows, **choices)
        self.flows = json.loads(self.passes("flows", "journal", "policy", "--all", "--statement", "statement"))
        self.one_verdict()

    def one_verdict(self):
        self.assertEqual([check["id"] for check in self.flows["checks"] if not check["holds"]], [])
        rows = {row["id"]: row for row in self.flows["purposes"]}
        for said in self.statement["verdicts"]:
            if said["id"].startswith("pays:purpose:"):
                work = rows[said["subject"]]
                ends = (work["toDate"] or work)["range"]
                self.assertTrue(ends["low"] is None or said["low"] is not None and int(ends["low"]) <= int(said["low"]), [work, said])
                self.assertTrue(ends["high"] is None or said["high"] is not None and int(ends["high"]) >= int(said["high"]), [work, said])
                self.assertIn(work["verdict"], ("unknown", *([ANSWERS.get(said["answer"], said["answer"])] if said["firm"] else [])), [work, said])

    def state(self, *rows, **choices):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.home / "events").write_text("".join(json.dumps(row) + "\n" for row in rows))
        (self.home / "policy").write_text(json.dumps(policy(**choices)))
        (self.home / "journal").write_text(self.passes("book", "events", "policy"))
        self.journal = [json.loads(row) for row in (self.home / "journal").read_text().splitlines()]
        (self.home / "statement").write_text(self.passes("close", "journal", "policy", "--refs", "all"))
        self.statement = json.loads((self.home / "statement").read_text())
        self.assertEqual([check["id"] for check in self.statement["checks"] if not check["holds"]], [])

    def passes(self, *words):
        run = self.gaiap(*words)
        self.assertEqual(run.returncode, 0, run.stderr)
        return run.stdout

    def gaiap(self, *words):
        run = subprocess.run([PROGRAM, *words], text=True, capture_output=True, cwd=self.home)
        if "not built yet" in run.stderr:
            self.skipTest(f"This program has no {words[0]} yet")
        return run

    def says(self, number, *texts):
        for text in texts:
            self.assertIn(text, section(number))

    def trip(self, *brought, **choices):
        self.close(begins(1000), buy("b", HOUR, "fuel", 5, 50), begin("r", DAY, "run", "run-1", "quarry"), fuel("f", DAY, 5, "run-1"), lands("y", DAY + HOUR, "run-1", "foundry", *brought), **choices)

    def costs(self, *items, place="foundry"):
        return [int(self.pile(item, place)["cost"]) for item in items]

    def settles(self, row, got, want):
        if not needs_code(row):
            return self.assertEqual(got, want, f"{row} in docs/gaps.md is settled")
        self.assertNotEqual(got, want, f"The program now follows the text: set {row} in docs/gaps.md to settled")
        self.skipTest(f"{row} in docs/gaps.md: the program says {got}, the standard {want}")

    def holds(self, name, key="closing"):
        return sum(int(row[key]) for row in self.statement["position"] if row["line"] == name)

    def earned(self, name):
        return sum(int(row["amount"]) for row in self.statement["performance"] if row["line"] == name)

    def net(self, key="net"):
        return int(self.statement["result"][key])

    def change(self, name):
        return int(next(row["amount"] for row in self.statement["equity"] if row["line"] == name) or 0)

    def pile(self, item, place="aurora"):
        return next(row for row in self.statement["resources"] if (row["item"], row["place"]) == (item, place))

    def notes(self, kind, **wanted):
        return [row for row in self.statement["notes"] if row["kind"] == kind and all(row.get(key) == value for key, value in wanted.items())]

    def answer(self, name):
        return next(row for row in self.statement["verdicts"] if row["id"].startswith(name))

    def both_ends(self, name):
        return [None if self.answer(name)[end] is None else int(self.answer(name)[end]) // 100 for end in ("low", "high")]

    def cut(self, dimension):
        sums = {}
        for row in self.statement["performance"]:
            for part in row["detail"]:
                sums[part[dimension]] = sums.get(part[dimension], 0) + int(part["amount"]) * (1 if row["element"] == "revenue" else -1)
        return sums

    def verdict(self, name):
        return next(row["verdict"] for row in self.flows["purposes"] if row["id"] == name)

    def both_ways(self, name):
        work, said = next(row for row in self.flows["purposes"] if row["id"] == name), self.answer(f"pays:purpose:{name}")
        return work["verdict"], *([None if row[end] is None else int(row[end]) // 100 for end in ("low", "high")] for row in (work["range"], said))

    def same_verdict(self, name):
        said, words = self.answer(f"pays:purpose:{name}"), {"pays": "yes", "costs": "no", "unfinished": "no", "feeds": "quiet"}
        verdict = self.verdict(name)
        return (said["answer"] if said["firm"] else "unknown") in (verdict, words.get(verdict))

    def ends(self, unit="cr"):
        sums = {}
        for row in self.flows["ends"]:
            if row["unit"] == unit:
                sums[row["end"]] = sums.get(row["end"], 0) + int(row["amount"])
        return sums


class MinimumCases(Books):
    def requires(self, number, text):
        self.assertEqual(re.search(rf"^\| {number} \| .* \| (.*) \|$", section(804), re.M)[1], text)

    def test_01_own_storage_sets_no_price(self):
        self.requires(1, "Cash −100, stock +100, earnings 0. The 140 is shown apart")
        self.close(begins(1000), buy("b", HOUR, "water", 10, 100), quotes=[quote("water", "bid", 14, 10, 7 * DAY)])
        self.assertEqual([self.holds("cash"), self.holds("stock"), self.net()], [cr(1000 - 100), cr(100), 0])
        self.assertEqual([row["proceeds"] for row in self.statement["values"] if row["item"] == "water"], [str(cr(140))])

    def test_02_a_sale_with_a_fee(self):
        self.requires(2, "Cash 60 − 2 = +58 if settled, revenue 60, cost of sales 40, fees 2, profit 60 − 40 − 2 = 18, stock left 60")
        self.close(begins(1000), buy("b", HOUR, "water", 10, 100), sell("s", DAY, "water", 4, 60, line("fee", 2)))
        self.assertEqual(self.holds("cash"), cr(1000 - 100 + 58))
        self.assertEqual([self.earned(name) for name in ("sales", "cost-of-sales", "fees")] + [self.net(), self.holds("stock")], [cr(60), cr(40), cr(2), cr(18), cr(60)])

    def test_03_one_bid_serves_one_place(self):
        self.requires(3, "At most 10 × 2 = 20 cr across both. Ten units unmatched")
        self.close(begins(1000), buy("a", HOUR, "ore", 10, 10), buy("b", HOUR, "ore", 10, 10, place="borealis"), quotes=[quote("ore", "bid", 2, 10, 7 * DAY)])
        self.assertEqual([(row["proceeds"], row["unmatched"]) for row in self.statement["values"] if row["item"] == "ore"], [(str(cr(20)), "10")])

    def test_04_up_and_down_stay_two_lines(self):
        self.requires(4, "Net zero. Two open lines, 100 + 100 = 200 cr gross. No sale or repair is guessed")
        self.close(begins(500), count("up", 2 * DAY, 600), count("down", 4 * DAY, 500))
        self.assertEqual([self.net(), self.statement["performance"], self.change("unidentified")], [0, [], 0])
        self.assertEqual(sorted((row["side"], row["amount"]) for row in self.notes("unidentified")), [("in", str(cr(100))), ("out", str(cr(100)))])

    def test_05_a_package_is_owned_once(self):
        self.requires(5, "The owner tracks one lot, the carrier tracks custody and exposure. It is owned once")
        crates = goods("crate", 20)
        self.close(begins(1000), buy("b", HOUR, "crate", 20, 40), begin("p", DAY, "parcel", "parcel-1", "aurora", crates, party="kestrel"))
        self.assertEqual([self.pile("crate")["states"]["away"], self.holds("stock")], ["20", cr(40)])
        carries = event("p", "begin", DAY, {"as": "custody", "goods": [crates], "exposed": str(cr(50))}, entity="kestrel", lot="parcel-1", place="hold", party="lantern")
        self.close(begins(10, entity="kestrel"), carries, entity="kestrel", parties=[{"id": "kestrel", "kind": "self"}, {"id": "lantern", "kind": "independent"}])
        self.assertEqual([[row["closing"] for row in self.statement["custody"]], self.holds("stock")], [["20"], 0])
        self.assertEqual([row["amount"] for row in self.notes("exposure", side="at-most")], [str(cr(50))])

    def test_06_a_late_receipt_that_comes_twice(self):
        self.requires(6, "The issued view is kept, one correction is added, no cash moves twice")
        late = event("b2", "buy", HOUR, {"goods": [goods("water", 10, 90)], "by": [CASH]}, known=9 * DAY, corrects="b", revision=2, place="aurora", party="kestrel")
        week = {"fromMs": "0", "toMs": str(7 * DAY), "knownByMs": str(8 * DAY)}
        self.close(begins(1000), buy("b", HOUR, "water", 10, 100), late, late, period={**week, "knownByMs": str(10 * DAY)}, prior=week)
        row = next(row for row in self.statement["position"] if row["line"] == "cash")
        self.assertEqual([row["prior"]["then"], row["prior"]["now"], row["closing"]], [str(cr(900)), str(cr(910)), str(cr(910))])
        self.assertEqual([entry["id"] for entry in self.journal], ["start", "b", "b2"])

    def test_07_a_job_outlives_its_assignment(self):
        self.requires(7, "It stays restricted, with an accountable officer, until cancelled, finished or handed over in writing")
        order = event("o", "begin", HOUR, {"as": "bid", "cash": [{"place": "treasury", "amount": str(cr("40.40"))}]}, lot="bid-1", place="aurora", purpose="guest-water", actor="pilot-1")
        self.close(begins(1000), order, hours("gone", 2 * DAY, offline=1), purposes=[purpose("guest-water", "standing", "earn")])
        self.assertEqual([self.holds("restricted"), self.holds("cash", "opening")], [cr("40.40"), cr(1000)])
        work = next(row for row in self.flows["purposes"] if row["id"] == "guest-water")
        self.assertEqual([(row["lot"], row["amount"]) for row in work["waiting"] if row["what"] == "restricted"], [("bid-1", str(cr("40.40")))])
        self.assertEqual(work["authority"]["officer"], "pilot-2")

    def test_08_a_quote_changes_no_earned_income(self):
        self.requires(8, "Earnings 52 − 40 = +12 cr, surplus 52 − 56 = −4 cr. A new quote alone cannot change earned income")
        for asks in ([], [quote("water", "ask", 14, 10, 7 * DAY)]):
            self.close(begins(1000), buy("b", HOUR, "water", 4, 40), sell("s", DAY, "water", 4, 52), quotes=asks)
            self.assertEqual(self.net(), cr(12))

    def test_09_one_hauler_serves_one_plan(self):
        self.requires(9, "Capacity counts once in the joint plan, or the shortage is named")
        self.skipTest("Waits for the program of section 500 and a shape for the baseline, D14")

    def test_10_a_tank_nobody_counted(self):
        self.requires(10, "Availability is unknown. Never zero use, never full readiness")
        self.close(begins(1000), buy("b", HOUR, "fuel", 5, 10), uses=[{"item": "fuel", "place": "aurora", "designation": "supply"}])
        left = self.answer("in-stock:fuel")
        self.assertEqual([left["low"], left["high"], left["firm"]], ["0", "5", False])

    def test_11_units_without_a_cost(self):
        self.requires(11, "Known cost 60 × 5 ÷ 10 = 30 cr, 2 unpriced units sold, profit \"at most\" ([303])")
        gift = event("g", "gain", HOUR, {"how": "given", "goods": [goods("water", 4, None)]}, place="aurora", party="vega")
        self.close(begins(1000), buy("b", HOUR, "water", 6, 60), gift, sell("s", DAY, "water", 5, 75, purpose="guest-water"), purposes=[purpose("guest-water", "standing", "earn")])
        self.assertEqual([self.earned("cost-of-sales"), [row["amount"] for row in self.notes("unpriced", side="used")]], [cr(30), ["2"]])
        self.assertEqual(self.verdict("guest-water"), "unknown")

    def test_12_a_gap_explained_in_part(self):
        self.requires(12, "62 cr of sales on day 2, 100 − 62 = 38 cr still open since day 2 ([203])")
        proof = event("s", "earn", 2 * DAY, {"services": [{"as": "water"}], "by": [line("gap", 62, of="up", place="treasury")]}, known=5 * DAY, place="aurora", party="vega")
        self.close(begins(500), count("up", 2 * DAY, 600), proof)
        self.assertEqual([self.earned("services"), [(row["amount"], row["oldestMs"]) for row in self.notes("unidentified")]], [cr(62), [(str(cr(38)), str(2 * DAY))]])

    def test_13_in_one_tick_arrivals_come_first(self):
        self.requires(13, "Cost of sales 4 × 240 ÷ 20 = 48 cr ([205])")
        self.close(begins(1000), buy("a", HOUR, "water", 10, 100), sell("before", DAY, "water", 4, 80), buy("then", DAY, "water", 10, 140))
        self.assertEqual([self.earned("cost-of-sales"), self.holds("stock")], [cr(48), cr(240 - 48)])

    def test_14_a_trip_without_prices(self):
        self.requires(14, "Ore 30 cr, gas 20 cr ([304])")
        self.trip(goods("ore", 24), goods("gas", 16))
        self.assertEqual(self.costs("ore", "gas"), [cr(30), cr(20)])

    def test_15_idle_capacity(self):
        self.requires(15, "40 cr into goods, 20 cr idle ([305])")
        rent = event("r", "spend", DAY, {"by": [line("payable", 60, lot="rent-1")], "into": [{"to": "job-1", "as": "upkeep", "weight": "8"}, {"as": "idle", "weight": "4"}]}, party="yard")
        made = event("y", "yield", 2 * DAY, {"used": [goods("ore", 8)], "goods": [goods("plate", 8)], "final": True}, lot="job-1")
        self.close(begins(1000), buy("b", HOUR, "ore", 8, 16, place="foundry"), begin("j", DAY, "job", "job-1", "foundry", goods("ore", 8)), rent, made)
        self.assertEqual([self.pile("plate", "foundry")["cost"], self.earned("idle-capacity")], [str(cr(16 + 40)), cr(20)])

    def test_16_a_buy_order_filled_in_part(self):
        self.requires(16, "18.18 cr paid, 2.02 cr back, 20.20 cr still set aside ([302])")
        order = event("o", "begin", HOUR, {"as": "bid", "cash": [{"place": "treasury", "amount": str(cr("40.40"))}]}, lot="bid-1", place="aurora")
        fill = event("f", "buy", DAY, {"goods": [goods("water", 2, 18)], "charges": [line("fee", "0.18")], "by": [line("escrow", "20.20")], "back": [cash("2.02")]}, lot="bid-1", party="vega")
        self.close(begins(1000), order, fill)
        self.assertEqual([self.holds("stock"), self.holds("restricted"), self.holds("cash")], [cr("18.18"), cr("20.20"), cr(1000) - cr("40.40") + cr("2.02")])

    def test_17_a_loss_and_its_insurance(self):
        self.requires(17, "Loss 80 + 30 = 110 cr and recovery 60 cr, on two lines ([309])")
        bought = event("b", "buy", HOUR, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": str(cr(80))}], "goods": [goods("crate", 10, 30)], "by": [CASH]}, place="aurora", party="vega")
        lost = event("l", "lose", DAY, {"cause": "raid", "plant": [{"lot": "ship-1"}], "goods": [goods("crate", 10)]}, place="aurora")
        self.close(begins(1000), bought, lost, event("i", "collect", 2 * DAY, {"from": [{"as": "recovery"}], "to": [cash(60)]}, party="insurer"))
        self.assertEqual([self.earned("casualties"), self.earned("recoveries")], [cr(80 + 30), cr(60)])

    def test_18_sold_and_bought_back(self):
        self.requires(18, "Sales 0, other cost 210 − 200 = 10 cr, stock 100 cr ([317])")
        sold = [begins(1000), buy("a", HOUR, "plate", 10, 100), sell("s", DAY, "plate", 10, 200)]
        self.close(*sold, event("b", "buy", 3 * DAY, {"goods": [goods("plate", 10, 210, of="s")], "by": [CASH]}, place="aurora", party="vega"))
        want = [0, cr(210 - 200), cr(100)]
        self.assertEqual([self.earned("sales"), self.earned("other-costs"), self.holds("stock")], want)
        self.close(*sold, buy("b", 3 * DAY, "plate", 10, 210, party="vega"))
        self.settles("D04", [self.earned("sales"), self.earned("other-costs"), self.holds("stock")], want)

    def test_19_a_job_that_does_not_move(self):
        self.requires(19, "Carry 25 cr, cost 70 − 25 = 45 cr ([318])")
        rows = [begins(1000), buy("b", HOUR, "ore", 28, 70, place="foundry"), begin("j", DAY, "job", "job-1", "foundry", goods("ore", 28))]
        self.close(*rows, days=10)
        self.assertEqual([row["amount"] for row in self.notes("sits-still", unit="cr")], [str(cr(70))])
        spent = event("w", "use", DAY, {"goods": [goods("ore", 18)], "from": {"lot": "job-1"}}, lot="job-1")
        written = event("k", "close", 10 * DAY, {"to": {"place": "foundry"}, "into": [{"as": "waste"}]}, lot="job-1")
        self.close(*rows, spent, written, days=10)
        self.assertEqual([self.holds("stock"), self.earned("waste")], [cr(25), cr(70 - 25)])

    def test_20_nobody_classified_the_buyer(self):
        self.requires(20, "Sales 90 cr, party `unknown`, on its own line ([101])")
        self.close(begins(1000), earn("s", DAY, 90, party="stranger-1"))
        self.assertEqual([self.earned("services"), self.net()], [cr(90), cr(90)])
        self.assertEqual([row["unknown"] for row in self.statement["performance"] if row["line"] == "services"], [str(cr(90))])

    def test_21_a_cost_without_a_purpose(self):
        self.requires(21, "97 cr by purpose, 11 cr under \"no purpose\", 97 + 11 = 108 ([108])")
        self.close(begins(1000), spend("a", HOUR, "fuel", 97, purpose="guest-water"), spend("b", DAY, "upkeep", 11), purposes=[purpose("guest-water", "standing", "earn")])
        self.assertEqual([(row["amount"], row["of"]) for row in self.notes("attribution", side="cost-with-a-purpose")], [(str(cr(97)), str(cr(97 + 11)))])
        self.assertEqual({row["id"]: row["cost"] for row in self.statement["purposes"]}, {"guest-water": str(cr(97)), None: str(cr(11))})

    def test_22_a_gap_that_turns_the_verdict(self):
        self.requires(22, "The verdict could be −1 or +4, so the 5 cr are material and the report stays provisional ([805])")
        self.skipTest("Waits for the program of section 500 and a shape for the baseline, D14")


class EventFinder(Books):
    def gives(self, title, *rows, owned=()):
        plant = [{"lot": lot, "item": "hull", "place": "aurora", "amount": str(cr(amount))} for lot, amount in owned]
        start = {"balances": [cash(5000)], "goods": [goods("fuel", 100, 500, place="aurora"), goods("charge", 20, 60, place="aurora")], "plant": plant}
        self.state(event("before", "open", 0, start), *rows)
        pairs = {tuple(":".join(move[end]["account"].split(":")[:2]) for end in ("from", "to")) for entry in self.journal if not entry["id"].startswith("before") for move in entry["moves"]}
        [row] = re.findall(rf"^\| {re.escape(title)} \|.*$", STANDARD, re.M)
        self.assertEqual({(left, right) for left, right in pairs if left != right and "memo:contra" not in (left, right)}, set(re.findall(r"`([a-z]+:[a-z]+) → ([a-z]+:[a-z]+)`", row)))

    def test_sell_intel_maps_advice_or_safe_passage(self):
        self.gives("Sell intel, maps, advice or safe passage", earn("e", DAY, 9))

    def test_pay_a_toll_a_tow_or_safe_passage_on_the_way(self):
        paid = lambda name, *into: event(name, "spend", DAY, {"by": [CASH], "into": list(into)}, party="vega")
        self.gives("Pay a toll, a tow or safe passage on the way", begin("t", HOUR, "run", "trip-1", "aurora"), paid("a", {**line("fee", 5), "to": "trip-1"}), paid("b", line("fee", 5)))

    def test_prepare_to_move_a_mobile_base_or_a_station_then_move_it(self):
        self.gives("Prepare to move a mobile base or a station, then move it", begin("p", HOUR, "reserve", "jump-1", "aurora", goods("fuel", 50)),
                   event("j", "use", DAY, {"goods": [goods("fuel", 50)], "from": {"lot": "jump-1"}, "into": [{"as": "fuel"}]}, lot="jump-1"))

    def test_buy_a_licence_for_a_ship_design(self):
        self.gives("Buy a licence for a ship design", event("l", "begin", HOUR, {"as": "right", "cash": [{"place": "treasury", "amount": str(cr(500))}]}, lot="hull-licence", party="empire"))
        self.assertEqual(self.holds("rights"), cr(500))

    def test_sell_a_ship_facility_or_station(self):
        self.gives("Sell a ship, facility or station", event("s", "sell", DAY, {"plant": [{"lot": "station-1", "amount": str(cr(840))}], "charges": [line("fee", 40)], "by": [CASH]}, party="vega"),
                   owned=[("station-1", 700)])
        self.says(307, "Gain 840 − 700 = 140 and fees 40, on two lines. Together 140 − 40 = 100")
        self.assertEqual([self.earned(name) for name in ("disposal-gains", "fees")] + [self.net()], [cr(140), cr(40), cr(100)])

    def test_fight_in_the_arena(self):
        self.gives("Fight in the arena", use("a", DAY, "charge", 3, "supplies"))

    def test_a_ships_generator_feeds_a_station(self):
        self.gives("A ship's generator feeds a station", use("own", DAY, "fuel", 6, "upkeep"), use("other", DAY, "fuel", 6, "aid", party="kestrel"))

    def test_an_empire_or_a_station_takes_a_facility(self):
        self.gives("An empire or a station takes a facility", event("x", "lose", DAY, {"cause": "seizure", "plant": [{"lot": "mill-1"}]}, party="empire"), owned=[("mill-1", 40)])

    def test_fine_another_player_or_be_fined_by_another_faction(self):
        self.gives("Fine another player, or be fined by another faction", event("in", "collect", DAY, {"from": [{"as": "support"}], "to": [cash(5)]}, party="vega"), spend("out", DAY, "penalty", 5, party="vega"))

    def test_others_post_freight_at_an_own_station(self):
        self.gives("Others post freight at an own station", earn("fee", DAY, 25), earn("premium", 2 * DAY, 6))

    def test_a_package_insured_at_an_own_station_is_lost(self):
        self.gives("A package insured at an own station is lost", spend("cover", DAY, "credit", 200, party="vega"),
                   event("debt", "collect", 2 * DAY, {"from": [{"as": "recovery"}], "to": [cash(300)]}, party="kestrel"))

    def test_cancel_a_commission(self):
        escrow = lambda amount: line("escrow", amount)
        self.gives("Cancel a commission", event("before-1", "begin", HOUR, {"as": "build", "cash": [{"place": "treasury", "amount": str(cr(500))}]}, lot="hull-1", place="aurora", party="yard"),
                   event("before-2", "spend", 2 * HOUR, {"by": [escrow(50)], "into": [{"to": "hull-1"}]}, lot="hull-1", party="yard"),
                   event("parts", "buy", 3 * HOUR, {"goods": [goods("plate", 10, 120)], "by": [escrow(120)]}, lot="hull-1", place="aurora", party="yard"),
                   event("c", "close", DAY, {"cash": [{"place": "treasury"}], "into": [{"as": "waste"}]}, lot="hull-1"))
        plates = self.pile("plate")
        self.assertEqual([plates["closing"], plates["cost"], self.net()], ["10", str(cr(120)), -cr(50)])

    def test_lose_a_ship_with_its_cargo_and_the_jobs_on_board(self):
        self.gives("Lose a ship with its cargo and the jobs on board", begin("before-1", HOUR, "job", "job-1", "aurora", goods("fuel", 10)),
                   event("before-2", "use", 2 * HOUR, {"goods": [goods("fuel", 10)], "from": {"lot": "job-1"}}, lot="job-1"),
                   event("x", "lose", DAY, {"cause": "raid", "plant": [{"lot": "ship-1"}], "goods": [goods("charge", 5)]}, place="aurora"),
                   event("y", "close", DAY, {"into": [{"as": "loss"}]}, lot="job-1"), owned=[("ship-1", 80)])

    def test_the_group_ends(self):
        self.gives("The group ends", event("share", "pay", DAY, {"from": [CASH], "to": [line("distributed", 90)]}, party="pilot-5"),
                   event("left", "lose", DAY, {"cause": "given-up", "plant": [{"lot": "workshop-1"}]}), owned=[("workshop-1", 40)])
        self.assertEqual([self.change("distributed"), self.net()], [-cr(90), -cr(40)])


class Reports(Books):
    def test_the_first_decision(self):
        self.assertIn("**Profit is 52 − 40 = 12 cr.**", STANDARD)
        self.says(801, "| 152 + 60 = 0 + 212 |", "| 200 + 52 = 40 + 212 |")
        self.close(begins(100, goods("water", 10, 100, place="aurora")), earn("guests", DAY, 52), use("water", DAY, "water", 4, "supplies"))
        self.assertEqual([self.holds("cash"), self.holds("stock"), self.pile("water")["closing"], self.net(), self.change("closing")], [cr(152), cr(60), "6", cr(12), cr(212)])
        self.assertEqual(self.ends(), {"held": cr(212), "used": cr(40)})

    def test_102_goods_in_the_locker_of_a_friend(self):
        self.says(102, "20 plates that cost 30 cr", "Stock stays 30 cr: 0 free and 30 with others")
        self.close(begins(1000), buy("b", HOUR, "plate", 20, 30), begin("p", DAY, "parcel", "locker-5", "aurora", goods("plate", 20), party="pilot-5"))
        self.assertEqual([self.holds("stock"), self.pile("plate")["states"]["free"], self.pile("plate")["states"]["away"]], [cr(30), "0", "20"])

    def test_105_what_a_receipt_was_for(self):
        self.says(105, "Earned: 52. Income with support: 52 + 5 = 57. New money for the group: 100 − 15 = 85.")
        rows = [event("start", "open", 0, {"balances": [line("cash", 15, place="wallet:pilot-1")]}), earn("guests", HOUR, 52),
                event("bonus", "collect", HOUR, {"from": [{"as": "support"}], "to": [cash(5)]}, party="reserve"),
                event("loan", "collect", HOUR, {"from": [{"as": "borrowed", "lot": "note-1"}], "to": [cash(20)]}, party="vega"),
                event("own", "move", HOUR, {"cash": [{"place": "wallet:pilot-1", "amount": str(cr(15))}], "to": {"place": "treasury"}}, actor="pilot-1"),
                event("found", "gap", HOUR, {"how": "found", "cash": [{"place": "treasury", "amount": str(cr(8))}]})]
        self.close(*rows)
        self.assertEqual([self.earned("services"), self.net(), sum(int(row["in"]) for row in self.statement["cash"])], [cr(52), cr(57), cr(85)])
        self.assertEqual([self.holds("borrowings"), self.change("unidentified")], [cr(20), cr(8)])

    def test_108_hours_that_nobody_recorded(self):
        self.says(108, "| Not recorded | Nobody wrote it down | 20 |", "| Total | | 240 |", "They are not idle time")
        self.close(begins(1000), hours("h", 5 * DAY, work=150, travel=40, wait=20, idle=10), days=10)
        row = next(row for row in self.statement["hours"] if row["pilot"] == "pilot-1")
        self.assertEqual([int(row[key]) // HOUR for key in ("working", "travelling", "waiting", "idle", "notRecorded", "span")], [150, 40, 20, 10, 20, 240])

    def test_108_costs_with_a_purpose(self):
        self.says(108, "Of 108 cr of cost, 81 cr have a purpose. 81 ÷ 108 = 75 %. The report prints the 27 cr that have none: 81 + 27 = 108.")
        self.close(begins(1000), spend("a", DAY, "upkeep", 81, purpose="watch"), spend("b", DAY, "upkeep", 27), purposes=[purpose("watch", "standing", "defend", days=7)])
        [note] = self.notes("attribution", side="cost-with-a-purpose")
        self.assertEqual((note["amount"], note["of"]), (str(cr(81)), str(cr(108))))

    def test_201_two_records_disagree(self):
        self.says(201, "When two records of the same event disagree, book what both support. The rest is unexplained")
        rest = event("rest", "collect", DAY, {"from": [line("receivable", 10)], "to": [CASH], "basis": "uncertain"}, party="vega")
        self.close(begins(100, goods("water", 10, 50, place="aurora")), {**sell("s", DAY, "water", 10, 90), "evidence": ["wallet-log-7", "fill-7"]}, rest)
        self.assertEqual([self.earned("sales"), self.holds("cash")], [cr(90), cr(190)])
        self.settles("R32", [row["lot"] for row in self.statement["open"] if row["account"].endswith(":uncertain")], ["rest"])

    def test_201_like_sales_in_one_entry(self):
        self.says(201, "Like events may be one entry when they share every cell, the pilot, the purpose and the price")
        self.close(begins(100, goods("water", 10, 30, place="aurora")), {**sell("s", DAY, "water", 3, 45), "evidence": ["fill-1", "fill-2", "fill-3"]})
        self.settles("R63", [self.earned("sales"), self.earned("cost-of-sales"), self.journal[-1]["evidence"]], [cr(45), cr(9), ["fill-1", "fill-2", "fill-3"]])

    def test_305_a_machine_without_a_record(self):
        self.says(305, "count before and after, and book the job by its recipe. What the recipe does not explain is unexplained")
        guess = {"basis": "estimated"}
        start = event("b", "begin", DAY, {"as": "job", "goods": [goods("ore", 30)], "from": {"place": "quarry"}, "makes": [goods("plate", 10)], "recipe": "plate-from-ore", **guess}, lot="job-1", place="quarry")
        ends = event("y", "yield", DAY + HOUR, {"used": [goods("ore", 30)], "goods": [goods("plate", 10)], "final": True, **guess}, lot="job-1")
        seen = event("c", "count", 7 * DAY, {"goods": [goods("ore", 0), goods("plate", 9)]}, place="quarry")
        self.close(begins(100, goods("ore", 30, 60, place="quarry")), start, ends, seen)
        self.settles("M08", [self.pile("plate", "quarry")["closing"], self.holds("stock"), self.change("unidentified")], ["9", cr(54), -cr(6)])

    def test_317_a_go_between(self):
        self.says(317, "A party that only passes goods or money on to a related party is itself related.")
        friends = [{"id": name, "kind": kind} for name, kind in {**PARTIES, "pilot-6": "related"}.items()]
        back = event("b", "buy", 2 * DAY, {"goods": [goods("plate", 10, 101, of="s")], "by": [CASH]}, place="aurora", party="pilot-6")
        self.close(begins(100, goods("plate", 10, 80, place="aurora")), sell("s", DAY, "plate", 10, 100, party="pilot-5"), back, parties=friends)
        self.settles("C02", [self.earned("sales"), self.earned("other-costs"), self.holds("stock")], [0, cr(1), cr(80)])

    def test_317_one_purchase_two_sales(self):
        self.says(317, "for all matched units of one deal together")
        shelf = begins(1000, goods("plate", 20, 200, place="aurora"))
        self.close(shelf, sell("a", DAY, "plate", 10, 200), sell("c", 2 * DAY, "plate", 10, 100), buy("b", 3 * DAY, "plate", 20, 300, party="vega"))
        self.assertEqual([self.statement["result"]["net"], self.earned("other-costs"), self.earned("disposal-gains"), self.holds("stock")], ["0", 0, 0, cr(200)])

    def test_317_back_with_a_fee(self):
        self.says("103.2", "An amount made of parts, such as the kinds of cost in a job, is shared as a whole first.")
        both, sold, cost = 101 + 1, 100, 80
        back = event("b", "buy", 3 * DAY, {"goods": [goods("plate", 2, "1.01")], "charges": [line("fee", "0.01")], "by": [CASH]}, place="aurora", party="vega")
        self.close(begins(1000, goods("plate", 1, "0.80", place="aurora")), sell("s", DAY, "plate", 1, 1), back)
        self.settles("D80", [self.net(), self.holds("stock")], [sold - both // 2, cost + both // 2])

    def test_317_special_cases(self):
        self.says(317, "| With a fee | Price and fee are one amount ([103.2](#1032--rounding)). The fee is part of the difference |")
        shelf = begins(1000, goods("plate", 10, 100, place="aurora"))
        fee = event("b", "buy", 2 * DAY, {"goods": [goods("plate", 10, 210)], "charges": [line("fee", 2)], "by": [CASH]}, place="aurora", party="vega")
        self.close(shelf, sell("s", DAY, "plate", 10, 200), fee)
        self.assertEqual([self.earned("sales"), self.earned("other-costs"), self.holds("stock")], [0, cr(212 - 200), cr(100)])

    def test_317_bought_first(self):
        self.says(317, "They leave at the price they came for: 200 − 210 = −10 cr. The shelf holds 100 + 210 − 210 = 100 cr as before.",
                  "| At the same moment | What comes in counts first ([205]). So it was bought and goes back, before anything else leaves |")
        self.says(303, "Only what goes back to its seller leaves at the price it came for ([317] (6)).")
        start, shop = begins(1000, goods("plate", 10, 100, place="aurora")), [purpose("shop", "standing", "earn")]
        found = []
        for came, went, units, paid, names in ((DAY, 2 * DAY, 10, 210, "bs"), (DAY, DAY, 10, 210, "bs"), (DAY, DAY, 10, 210, "sb"), (DAY, 2 * DAY, 4, 84, "bs")):
            self.close(start, buy(names[0], came, "plate", units, paid, party="vega", purpose="shop"), sell(names[1], went, "plate", 10, 200, purpose="shop"),
                       count("c", 7 * DAY, 1200 - paid), shelf(plate=units), purposes=shop)
            found.append([self.net(), self.earned("sales"), self.holds("stock"), *self.both_ways("shop")[1:]])
        hauler = lambda lot, amount: {"plant": [{"lot": lot, "item": "hauler", "amount": str(cr(amount))}], "by": [CASH]}
        fleet = event("start", "open", 0, {"balances": [cash(1000)], "plant": [{"lot": "ship-1", "item": "hauler", "place": "aurora", "amount": str(cr(80))}]})
        self.close(fleet, event("b", "buy", DAY, hauler("ship-2", 500), place="aurora", party="pilot-5"), event("s", "sell", 2 * DAY, {"plant": [{"lot": "ship-1", "amount": str(cr(500))}], "by": [CASH]}, place="aurora", party="pilot-5"))
        found.append([self.net(), self.holds("plant")])
        whole, part = [-cr(10), 0, cr(100), [-10, -10], [-10, -10]], [cr(56), cr(120), cr(40), [56, 56], [56, 56]]
        self.settles("E33", found, [whole, whole, whole, part, [0, cr(80)]])

    def test_317_one_partner_at_two_stations(self):
        self.says(317, "Each trip earns 120 − 80 = 40 cr, all three 3 × 40 = 120 cr, and the shop `pays`.", "what lies at another station is another thing, also a ship or a facility. From anybody else, or if nobody wrote the station down, they are matched |")
        found, places = [], [place("treasury"), place("aurora"), place("borealis")]
        for sold in (3, 2):
            rows = []
            for trip in range(3):
                time = (2 * trip + 1) * 20 * HOUR
                rows += [buy(f"b{trip}", time, "plate", 10, 80, party="kestrel", purpose="shop"), event(f"m{trip}", "move", time + HOUR, {"goods": [goods("plate", 10)], "from": {"place": "aurora"}, "to": {"place": "borealis"}})]
                rows += [event(f"s{trip}", "sell", time + 2 * HOUR, {"goods": [goods("plate", 10, 120)], "by": [CASH]}, place="borealis", party="kestrel", purpose="shop")] * (trip < sold)
            left = event("shelf", "count", 7 * DAY, {"goods": [{"item": "plate", "units": str(10 * (3 - sold))}]}, place="borealis")
            self.close(begins(1000), *rows, count("c", 7 * DAY, 1000 - 240 + 120 * sold), left, purposes=[purpose("shop", "standing", "earn")], places=places)
            result = self.statement["result"]
            found.append([self.net(), self.earned("sales"), int(result["once"]), *self.both_ways("shop")])
        self.settles("E34", found, [[cr(120), cr(360), 0, "pays", [120, 120], [120, 120]], [cr(80), cr(240), 0, "pays", [80, 80], [80, 80]]])

    def test_317_sold_here_and_bought_there(self):
        self.says(317, "| At another place ([108] (6)) | Both deals stand if the party is `independent`, `autonomous` or `authority` ([101])")
        looks = [event(f"look-{there}", "count", 7 * DAY, {"goods": [goods("plate", units)]}, place=there) for there, units in (("aurora", 0), ("borealis", 10))]
        self.close(begins(1000, goods("plate", 10, 100, place="aurora")), sell("s", DAY, "plate", 10, 200, purpose="shop"), buy("b", 3 * DAY, "plate", 10, 210, place="borealis", party="vega", purpose="shop"),
                   count("c", 7 * DAY, 1000 + 200 - 210), *looks, purposes=[purpose("shop", "standing", "earn")], places=[place(name) for name in ("treasury", "aurora", "borealis")])
        self.assertEqual([self.net(), self.earned("sales"), self.verdict("shop")], [cr(200 - 100), cr(200), "pays"])
        self.settles("E63", self.both_ways("shop"), ("pays", [100, 100], [100, 100]))

    def test_317_a_workshop_at_another_place(self):
        self.says(317, "what lies at another station is another thing, also a ship or a facility.")
        found, places = [], [place("treasury"), place("aurora"), place("borealis")]
        workshop = lambda lot, amount: {"plant": [{"lot": lot, "item": "workshop", "amount": str(cr(amount))}], "by": [CASH]}
        first = event("start", "open", 0, {"balances": [cash(1000)], "plant": [{"lot": "shop-1", "item": "workshop", "place": "aurora", "amount": str(cr(700))}]})
        for party, there in (("kestrel", "borealis"), ("kestrel", "aurora"), ("pilot-5", "borealis")):
            gone = event("s", "sell", DAY, {"plant": [{"lot": "shop-1", "amount": str(cr(840))}], "by": [CASH]}, place="aurora", party=party)
            self.close(first, gone, event("b", "buy", 3 * DAY, workshop("shop-2", 900), place=there, party=party), places=places)
            found.append([self.net(), self.holds("plant")])
        matched = [cr(840 - 900), cr(700)]
        self.settles("E39", found, [[cr(840 - 700), cr(900)], matched, matched])

    def test_317_a_ship_on_a_round_trip(self):
        self.says(317, "The two trades bring 500 − 500 = 0 cr, and the ship stands at 80 cr as before.")
        ship = event("start", "open", 0, {"balances": [cash(1000)], "plant": [{"lot": "ship-1", "item": "hauler", "place": "aurora", "amount": str(cr(80))}]})
        gone = event("s", "sell", DAY, {"plant": [{"lot": "ship-1", "amount": str(cr(500))}], "by": [CASH]}, place="aurora", party="pilot-5")
        back = event("b", "buy", 3 * DAY, {"plant": [{"lot": "ship-2", "item": "hauler", "amount": str(cr(500))}], "by": [CASH]}, place="aurora", party="pilot-5")
        self.close(ship, gone, back)
        self.assertEqual(self.holds("cash"), cr(1000))
        self.settles("D65", [self.net(), self.holds("plant")], [0, cr(80)])

    def test_317_a_ship_for_one_credit(self):
        self.says(317, "The books show what was paid: 1 − 80 = −79 cr. The list of related parties shows what the price cost Lantern: 90 − 1 = 89 cr.")
        first = event("start", "open", 0, {"balances": [cash(1000)], "plant": [{"lot": "ship-1", "item": "hauler", "place": "aurora", "amount": str(cr(80))}]})
        self.close(first, event("s", "sell", 2 * DAY, {"plant": [{"lot": "ship-1", "amount": str(cr(1))}], "by": [CASH]}, place="aurora", party="pilot-5"),
                   quotes=[quote("hauler", "bid", 90, 1, 2 * DAY)])
        [friend] = [row for row in self.statement["friends"] if row["party"] == "pilot-5"]
        self.assertEqual((self.net(), friend["lost"]), (cr(1 - 80), str(cr(90 - 1))))

    def test_317_a_buyer_who_joins(self):
        self.says(317, "The plates cost 80 cr as before, and the 100 cr are what the pilot paid in.", "| After it was given away | Matched at a price of zero.")
        shelf, sold = begins(1000, goods("plate", 10, 80, place="aurora")), sell("s", DAY, "plate", 10, 100, party="pilot-5")
        gift = event("g", "use", DAY, {"goods": [goods("plate", 10)], "from": {"place": "aurora"}, "into": [{"as": "distributed"}]}, place="aurora", party="pilot-5")
        back = lambda amount: event("j", "gain", 3 * DAY, {"how": "contributed", "goods": [goods("plate", 10, amount)]}, place="aurora", party="pilot-5")
        found = []
        for rows in ((sold, back(100)), (sold, back(None)), (gift, back(None))):
            self.close(shelf, *rows)
            found.append([self.net(), self.holds("stock"), self.holds("contributed"), self.holds("distributed")])
        self.settles("D66", found, [[0, cr(80), cr(100), 0], [0, cr(80), cr(100), 0], [0, cr(80), 0, 0]])

    def test_317_a_swap_with_credits(self):
        self.says(317, "| After a swap that brought more credits than it had cost ([303] (7)) | These credits are the price of the sale |")
        swap = event("s", "buy", DAY, {"goods": [goods("ore", 1)], "give": [goods("plate", 10)], "back": [cash(499)]}, place="aurora", party="pilot-5")
        self.close(begins(1000, goods("plate", 10, 80, place="aurora")), swap, buy("b", 3 * DAY, "plate", 10, 500, party="pilot-5"))
        self.assertEqual(self.holds("cash"), cr(1000 + 499 - 500))
        self.settles("D68", [self.net(), self.holds("stock")], [-cr(500 - 499), cr(80)])

    def test_307_a_ship_for_sale(self):
        self.says(307, "It would bring 50 − 1 = 49. Written off 80 − 49 = 31")
        ship = event("start", "open", 0, {"balances": [cash(1000)], "plant": [{"lot": "ship-1", "item": "hauler", "place": "aurora", "amount": str(cr(80))}]})
        self.close(ship, quotes=[quote("hauler", "bid", 50, 1, 6 * DAY)], uses=[{"item": "hauler", "place": "aurora", "designation": "sale"}])
        self.settles("D67", self.short("hauler"), cr(80 - 50))

    def test_307_beyond_the_life(self):
        self.says(307, "After 31 days it has cost 60, not 62")
        permit = event("p", "begin", HOUR, {"as": "right", "cash": [{"place": "treasury", "amount": str(cr(60))}], "life": {"in": "days", "units": "30"}}, lot="permit-1", party="insurer")
        used = event("w", "wear", 31 * DAY, {"units": "31", "into": [{"as": "upkeep"}]}, lot="permit-1")
        self.close(begins(1000), permit, used, days=35)
        self.assertEqual([self.earned("upkeep"), self.holds("rights")], [cr(60), 0])

    def test_310_what_stands_behind_a_loan(self):
        self.says(310, "A thing pledged for two debts is printed with both.")
        owed = [event(f"loan-{name}", "collect", DAY, {"from": [line("borrowed", 100, lot=name)], "to": [CASH]}, party=party) for name, party in (("loan-1", "vega"), ("loan-2", "kestrel"))]
        behind = [event(f"pledge-{name}", "amend", DAY + HOUR, {"pledged": ["ship-1"]}, lot=name) for name in ("loan-1", "loan-2")]
        ship = event("start", "open", 0, {"balances": [cash(1000)], "plant": [{"lot": "ship-1", "item": "hauler", "place": "aurora", "amount": str(cr(80))}]})
        self.close(ship, *owed, *behind)
        self.assertEqual({row["account"].rpartition(":")[2] for row in self.statement["open"] if row["lot"] == "ship-1"}, {"loan-1", "loan-2"})
        lent = event("lend", "pay", HOUR, {"from": [CASH], "to": [line("lent", 100, lot="loan-3", dueMs=str(40 * DAY))]}, party="vega")
        self.close(begins(1000), lent, event("theirs", "amend", 2 * HOUR, {"pledged": ["their-hauler"]}, lot="loan-3"), days=10)
        asked = [note["subject"] for note in self.notes("insurance-claims")] + [row["lot"] for row in self.flows["findings"] if row["kind"] == "old-claim"]
        self.settles("D63", asked, [])

    def refused(self, *rows):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.home / "events").write_text("".join(json.dumps(row) + "\n" for row in rows))
        (self.home / "policy").write_text(json.dumps(policy()))
        return self.gaiap("book", "events", "policy").returncode != 0

    def test_312_a_debt_that_a_friend_forgives(self):
        self.says(312, "That is a contribution, and the result stays −40 cr.")
        lent = event("l", "collect", DAY, {"from": [line("borrowed", 500, lot="loan-1")], "to": [CASH]}, party="pilot-5")
        forgives = lambda word: event("f", "apply", 3 * DAY, {"from": [line(word, 500)], "to": [line("borrowed", 500, lot="loan-1")]}, party="pilot-5")
        self.close(begins(1000), lent, spend("w", 2 * DAY, "labor", 40), forgives("contributed"))
        self.assertEqual([self.net(), self.holds("contributed"), self.holds("cash")], [-cr(40), cr(500), cr(1460)])
        self.settles("D69", self.refused(begins(1000), lent, forgives("gain")), True)

    def test_312_a_gift_of_old_plates(self):
        self.says(312, "The distribution is 10 cr, and 80 − 10 = 70 cr are a loss.")
        gift = event("g", "use", 2 * DAY, {"goods": [goods("plate", 10)], "from": {"place": "aurora"}, "into": [{"as": "distributed"}]}, place="aurora", party="pilot-5")
        self.close(begins(1000, goods("plate", 10, 80, place="aurora")), gift, quotes=[quote("plate", "bid", 1, 10, 2 * DAY)])
        self.settles("D70", [self.net(), self.holds("distributed")], [-cr(70), -cr(10)])

    def test_302_a_berth_for_thirty_days(self):
        self.says(302, "After 10 days 60 × 10 ÷ 30 = 20 cr are earned, and 60 − 20 = 40 cr are unearned.")
        paid = event("p", "collect", HOUR, {"from": [line("unearned", 60, lot="berth-1")], "to": [cash(60)]}, party="vega")
        passed = event("t", "earn", 10 * DAY + HOUR, {"services": [{"as": "berth"}], "by": [line("unearned", 20, lot="berth-1")]}, party="vega")
        self.close(begins(100), paid, passed, days=11)
        self.assertEqual([self.holds("cash"), self.holds("unearned"), self.earned("services"), self.net()], [cr(160), cr(40), cr(20), cr(20)])

    def test_310_a_tenth_of_the_sales(self):
        self.says(310, "Sales of 3,000 cr bring Vega 3,000 ÷ 10 = 300 cr. Of these 300 × 1,000 ÷ 1,500 = 200 pay the loan back, and 300 − 200 = 100 cr are interest.")
        lent = event("l", "collect", HOUR, {"from": [line("borrowed", 1000, lot="loan-1")], "to": [cash(1000)]}, party="vega")
        paid = event("r", "pay", 3 * DAY, {"from": [cash(300)], "to": [line("borrowed", 200, lot="loan-1"), line("interest", 100, lot="loan-1")]}, party="vega")
        grown = event("i", "spend", 3 * DAY, {"by": [line("interest", 100, lot="loan-1")], "into": [line("interest", 100)]}, party="vega")
        self.close(begins(100, goods("plate", 30, 2400, place="aurora")), lent, sell("s", 2 * DAY, "plate", 30, 3000, party="kestrel"), grown, paid)
        self.assertEqual([self.holds("borrowings"), self.earned("finance-cost"), self.net(), self.holds("cash")], [cr(800), cr(100), cr(3000 - 2400 - 100), cr(100 + 1000 + 3000 - 300)])

    def test_317_sold_and_still_in_use(self):
        self.says(310, "Lantern still has the refinery and owes 500 cr, and each cycle pays back 5 × 500 ÷ 500 = 5 cr.")
        self.says(317, "nor what the group goes on using, unless it pays what others pay")
        has = event("start", "open", 0, {"balances": [cash(100)], "plant": [{"lot": "refinery-1", "item": "refinery", "place": "foundry", "amount": str(cr(80))}]})
        lent = event("l", "collect", HOUR, {"from": [line("borrowed", 500, lot="loan-1")], "to": [cash(500)]}, party="vega")
        paid = event("r", "pay", DAY, {"from": [cash(5)], "to": [line("borrowed", 5, lot="loan-1")]}, party="vega")
        self.close(has, lent, paid)
        self.assertEqual([self.holds("plant"), self.holds("borrowings"), self.net(), self.holds("cash")], [cr(80), cr(495), 0, cr(595)])

    def test_309_robbed_by_a_friend(self):
        self.says(309, "The names say that 40 cr went to a friend of the officer, and 64 − 40 = 24 cr to raiders.")
        robbed = [event(f"x-{party}", "lose", DAY, {"cause": "robbery", "goods": [goods("crate", units)]}, place="quarry", party=party) for party, units in (("pilot-5", 5), ("stranger-1", 3))]
        self.close(begins(1000, goods("crate", 8, 64, place="quarry")), *robbed)
        lost = next(row for row in self.statement["performance"] if row["line"] == "casualties")
        self.assertEqual([int(lost[key]) for key in ("amount", "related", "unknown")], [cr(64), cr(40), cr(24)])

    def test_314_for_those_who_stay(self):
        self.says(314, "After 7 days 84 × 7 ÷ 28 = 21 cr are earned and owed. If the pilot leaves then, nobody has paid for that work, and the 21 cr are a contribution ([312]).")
        owed = event("w", "spend", 7 * DAY - HOUR, {"by": [line("payable", 21, lot="stay-2")], "into": [line("labor", 21)]}, party="pilot-2")
        leaves = event("x", "apply", 8 * DAY, {"from": [line("contributed", 21)], "to": [line("payable", 21, lot="stay-2")]}, party="pilot-2")
        self.close(begins(1000), owed)
        self.assertEqual([self.holds("payables"), self.net()], [cr(21), -cr(21)])
        self.close(begins(1000), owed, leaves, days=9)
        self.assertEqual([self.holds("payables"), self.net(), self.holds("contributed"), self.holds("cash")], [0, -cr(21), cr(21), cr(1000)])

    def test_310_borrowed_fuel(self):
        self.says(310, "That took 40 × 2.50 = 100 cr: 80 for what was burned, and 100 − 80 = 20 cr as another cost.")
        debt = line("payable", 80, lot="fuel-owed")
        lent = event("c", "begin", HOUR, {"as": "custody", "goods": [goods("fuel", 100)], "exposed": "0"}, lot="fuel-vega", place="aurora", party="vega")
        taken = event("t", "move", 2 * HOUR, {"goods": [goods("fuel", 40)], "from": {"lot": "fuel-vega"}}, party="vega")
        owed = event("b", "buy", 2 * HOUR, {"goods": [goods("fuel", 40, 80)], "by": [debt]}, place="aurora", party="vega")
        back = event("g", "sell", 2 * DAY, {"goods": [goods("fuel", 40, 80)], "by": [debt]}, place="aurora", party="vega")
        self.close(begins(1000), lent, taken, owed, use("u", 3 * HOUR, "fuel", 40, "fuel"))
        self.assertEqual([[row["closing"] for row in self.statement["custody"]], self.earned("fuel"), self.holds("payables")], [["60"], cr(80), cr(80)])
        self.close(begins(1000), lent, taken, owed, use("u", 3 * HOUR, "fuel", 40, "fuel"), buy("n", DAY, "fuel", 40, 100), back, event("r", "close", 2 * DAY, {}, lot="fuel-vega", party="vega"))
        self.assertEqual([[row["closing"] for row in self.statement["custody"]], self.earned("fuel"), self.earned("other-costs"), self.earned("sales"), self.holds("payables"), self.holds("cash")], [["0"], cr(80), cr(20), 0, 0, cr(900)])

    def test_310_a_bill_that_nobody_pays(self):
        self.says(310, "The result is 200 − 80 − 200 = −80 cr.")
        claim = line("receivable", 200, lot="bill-1")
        shelf = begins(1000, goods("plate", 10, 80, place="aurora"))
        sold = event("s", "sell", DAY, {"goods": [goods("plate", 10, 200)], "by": [claim]}, place="aurora", party="pilot-5")
        self.close(shelf, sold, event("x", "spend", 3 * DAY, {"by": [claim], "into": [line("credit", 200)]}, party="pilot-5"))
        self.assertEqual([self.net(), self.earned("uncollectible")], [-cr(80), cr(200)])
        self.settles("D71", self.refused(shelf, sold, event("x", "apply", 3 * DAY, {"from": [claim], "to": [line("distributed", 200)]}, party="pilot-5")), True)

    def test_316_what_the_group_has_to_deliver(self):
        self.says(316, "List open orders, contracts, guarantees and freight in custody: what is promised, to whom, until when.")
        order = event("o", "begin", HOUR, {"as": "contract", "promised": str(cr(90)), "dueMs": str(5 * DAY)}, lot="contract-1", place="aurora", party="vega")
        self.close(begins(1000), order, days=10)
        self.assertEqual([row["kind"] for row in self.statement["open"] if row["account"] == "memo:promised"], ["promised-to-deliver"])
        self.settles("D64", [row["kind"] for row in self.flows["findings"] if row["lot"] == "contract-1" and row["kind"] == "old-claim"], [])

    def test_101_somebody_pays_a_bill(self):
        self.says(101, "If not, it is a contribution or support ([312]).")
        told = []
        for party, word in (("vega", "support"), ("pilot-5", "contributed")):
            self.close(begins(1000), event("bill", "spend", DAY, {"by": [line(word, 5)], "into": [line("fee", 5)]}, party=party))
            told.append([self.net(), self.holds("contributed"), self.holds("cash")])
        self.assertEqual(told, [[0, 0, cr(1000)], [-cr(5), cr(5), cr(1000)]])

    def test_101_shares_of_others(self):
        self.says(101, "Vega holds 30 of them: 130 × 30 ÷ 100 = 39 cr.")
        end = lambda account, **at: {"account": account, "lot": "class-a", **at}
        issue = lambda name, units: event(f"shares-{name}", "post", DAY, {"moves": [{"unit": "share:class-a", "amount": str(units), "from": end("holder:outstanding"), "to": end("holder:register", party=name)}]})
        paid = event("in", "collect", DAY, {"from": [{"as": "contributed"}], "to": [cash(30)]}, party="vega")
        self.close(begins(100), paid, issue("lantern", 70), issue("vega", 30), count("c", 7 * DAY, 130), parties=[{"id": name, "kind": kind} for name, kind in {**PARTIES, "vega": "related"}.items()])
        found = self.statement["outsiders"]
        self.assertEqual([found[name] for name in ("netAssets", "shares", "held", "amount")], [str(cr(130)), "100", "30", str(cr(39))])

    def test_103_kinds_of_cost(self):
        self.says("103.2", "Half of what it makes is done and takes 6 ÷ 2 = 3 centi-cr. \"Fees\" comes first by name, so these are 2 of fees and 1 of fuel.")
        paid = [event(word, "spend", DAY, {"by": [CASH], "into": [{"to": "run-1", "as": word, "amount": "3"}]}, lot="run-1") for word in ("fuel", "fee")]
        half = event("y", "yield", 2 * DAY, {"goods": [goods("ore", 1)], "left": "1", "to": {"place": "foundry"}}, lot="run-1")
        ends = event("z", "close", 3 * DAY, {"into": [{"as": "kind"}]}, lot="run-1")
        self.close(begins(1000), begin("r", HOUR, "run", "run-1", "quarry"), *paid, half, ends)
        self.assertEqual([self.earned("fuel"), self.earned("fees"), self.holds("stock")], [3 - 1, 3 - 2, 3])

    def test_205_names_decide_nothing(self):
        self.says(805, "The cost of all that leaves its pools from that moment on ([303])")
        found, shop = [], [purpose("shop", "standing", "earn")]
        for first, last in (("a", "z"), ("z", "a")):
            typed = {**buy(last, DAY, "water", 10, 1, party="kestrel", purpose="shop"), "evidence": []}
            self.close(begins(1000, goods("water", 10, 40, place="aurora")), typed, sell(first, DAY, "water", 10, 30, purpose="shop"), count("c", 7 * DAY, 1029), shelf(water=10), purposes=shop)
            told = self.flows["purposes"][0]["range"]
            credit = event(first, "sell", DAY, {"goods": [goods("water", 10, 100)], "by": [line("receivable", 100, lot="claim-1")]}, place="aurora", party="pilot-5", purpose="shop")
            self.close(begins(1000, goods("water", 10, 30, place="aurora")), credit, event(last, "collect", DAY, {"from": [line("receivable", 40, lot="claim-1")], "to": [cash(40)]}, party="pilot-5"),
                       count("c", 7 * DAY, 1040), shelf(water=0), purposes=shop)
            sound = self.answer("solvent")
            lost = event("m", "lose", DAY, {"cause": "raid", "goods": [goods("plate", 9)]}, place="aurora", purpose="shop")
            self.close(begins(1000), buy(first, DAY, "plate", 20, 140, party="kestrel"), lost, event(last, "void", DAY, {}, known=2 * DAY, corrects=first, revision=2),
                       buy("b", 3 * DAY, "plate", 15, 120, party="kestrel", purpose="order-1"), count("c", 7 * DAY, 880), purposes=[*shop, purpose("order-1", "order", "earn")])
            order = self.answer("pays:purpose:order-1")["low"]
            unpaid = event(first, "sell", DAY, {"goods": [goods("plate", 10, 150)], "by": [line("receivable", 150, lot="claim-1")]}, place="aurora", party="vega", purpose="shop")
            self.close(begins(1000, goods("plate", 10, 100, place="aurora")), unpaid, event(last, "impair", DAY, {"cause": "credit", "claims": [line("receivable", 150, lot="claim-1")]}, party="vega"), count("c", 7 * DAY, 1000), purposes=shop)
            found.append([told["low"], told["high"], sound["low"], sound["high"], order, self.flows["purposes"][0]["result"]])
        self.settles("E35", found, [[str(cr(-10)), str(cr("9.50")), str(cr(1000)), str(cr(1100)), str(cr(-120)), str(cr(-100))]] * 2)

    def test_205_to_and_fro_in_one_tick(self):
        self.says(205, "The first begins, because its ore is there, whatever its entry is called: 10 − 10 + 10 = 10 ore.", "List them, and mark their costs `estimated` ([106]).")
        for there, back in (("a", "z"), ("z", "a")):
            trip = lambda name, source, target: event(name, "move", DAY, {"goods": [goods("ore", 10)], "from": {"place": source}, "to": {"place": target}})
            self.close(begins(1000, goods("ore", 10, 100, place="aurora")), trip(there, "aurora", "borealis"), trip(back, "borealis", "aurora"), places=[place("treasury"), place("aurora"), place("borealis")])
            moves = [move for entry in self.journal[1:] for move in entry["moves"]]
            self.assertEqual([self.pile("ore")["closing"], self.costs("ore", place="aurora"), self.net()], ["10", [cr(100)], 0])
            self.assertEqual([move["from"]["account"] for move in moves if move["from"]["account"].startswith("in:")], [])
            self.assertEqual({move["basis"] for move in moves if move["unit"] == "cr"}, {"estimated"})

    def test_203_a_cause_from_before_the_count(self):
        self.says(203, "The books now say 100 − 10 = 90 on day 4 as well, and nothing is open.")
        fee = spend("fee", 2 * DAY, "fee", 10, known=5 * DAY)
        self.close(begins(100), count("c", 4 * DAY, 90), fee)
        self.assertEqual([[row["amount"] for row in self.notes("unidentified")], self.net(), self.holds("cash")], [["0"], -cr(10), cr(90)])

    def test_204_two_mistakes(self):
        self.says(204, "The difference comes back, 3 − 2 = 1 cr.", "Its 3 cr come back, and 3 cr are booked there.")
        moved = []
        for amount, purpose_now in ((2, "haul"), (3, "scout")):
            self.close(begins(100), spend("fee", DAY, "fee", 3, purpose="haul"), spend("again", DAY, "fee", amount, purpose=purpose_now, known=2 * DAY, corrects="fee", revision=2),
                       purposes=[purpose(name, "order", "move") for name in ("haul", "scout")])
            moved.append(sorted(int(move["amount"]) for entry in self.journal[2:] for move in entry["moves"] if move["unit"] == "cr"))
        self.assertEqual(moved, [[cr(1)], [cr(3), cr(3)]])

    def test_205_a_write_down_comes_last(self):
        self.says(205, "With the write-down first, the sale would cost 4 × (240 − 32) ÷ 20 = 41.60 cr instead of 48.", "Entries with the same effective time have no order of their own.")
        off = event("a", "impair", DAY, {"cause": "price", "goods": [goods("water", 16, 32)]}, place="aurora")
        self.close(begins(1000, goods("water", 10, 100, place="aurora")), off, buy("b", DAY, "water", 10, 140), sell("s", DAY, "water", 4, 60))
        self.assertEqual([self.earned("cost-of-sales"), self.earned("impairment"), self.holds("stock")], [cr(48), cr(32), cr(160)])

    def test_303_one_fee_for_two_goods(self):
        self.says(303, "The ore takes 0.90 × 6 ÷ 9 = 0.60 cr and the gas 0.90 − 0.60 = 0.30 cr.")
        both = {"goods": [goods("ore", 2, 6), goods("gas", 5, 3)], "charges": [line("fee", "0.90")], "by": [CASH]}
        self.close(begins(1000), event("b", "buy", DAY, both, place="aurora", party="vega"))
        self.assertEqual(self.costs("ore", "gas", place="aurora"), [cr("6.60"), cr("3.30")])

    def test_403_a_job_that_delivers_in_parts(self):
        self.says("403.1", "Now 48 × 10 ÷ 40 = 12 and later 48 − 12 = 36")
        rows = [begins(1000), buy("b", HOUR, "ore", 30, 48, place="foundry"), begin("j", DAY, "job", "job-1", "foundry", goods("ore", 30)),
                event("run", "use", DAY + HOUR, {"goods": [goods("ore", 30)], "from": {"lot": "job-1"}}, lot="job-1"),
                event("first", "yield", 2 * DAY, {"goods": [goods("plate", 10)], "left": "30", "to": {"place": "foundry"}}, lot="job-1")]
        self.close(*rows)
        self.assertEqual([self.costs("plate"), self.holds("work-in-progress")], [[cr(12)], cr(36)])

    def test_403_a_bid_of_zero(self):
        self.says(403, "A price of zero is no price.")
        self.trip(goods("crystal", 10), goods("gravel", 40), quotes=[quote("crystal", "bid", 10, 10, 6 * HOUR, "foundry"), quote("gravel", "bid", 0, 40, 6 * HOUR, "foundry")])
        self.assertEqual([self.costs("crystal", "gravel"), self.pile("gravel", "foundry")["unpriced"]], [[cr(50), 0], "40"])

    def test_202_the_knowledge_cutoff(self):
        self.says(202, "| Booked on day 8 at 03:00 | Admitted | Yes, before the cutoff |", "| Had it been booked on day 9 | Admitted | No. It becomes a correction ([204]) |")
        filled = 6 * DAY + 23 * HOUR
        for booked, sales in ((7 * DAY + 3 * HOUR, 60), (8 * DAY + HOUR, 0)):
            self.close(begins(1000), earn("fill", filled, 60, known=booked))
            self.assertEqual(self.earned("services"), cr(sales))

    def test_202_an_entry_without_a_time(self):
        self.says(202, "An entry without an effective or an admitted time is not in the totals. List it with its amount. It does not stop the close.")
        self.state(begins(1000), {**earn("undated", DAY, 7), "effectiveMs": None})
        self.assertEqual([self.net(), [row["amount"] for row in self.notes("clock-missing")]], [0, [str(cr(7))]])
        self.settles("D02", self.gaiap("flows", "journal", "policy").stderr, "")

    def test_203_a_first_look_completes_the_opening(self):
        self.says(203, "The opening was 40 − 10 = 30 water, unpriced.", "Neither is income.")
        looked = event("look", "open", 0, {"goods": [goods("water", 30, None, place="borealis")]}, known=3 * DAY)
        seen = event("seen", "count", 3 * DAY, {"goods": [goods("water", 40, place="borealis")]})
        self.close(begins(1000), buy("b", 2 * DAY, "water", 10, 100, place="borealis"), looked, seen)
        store = self.pile("water", "borealis")
        self.assertEqual([store["opening"], store["closing"], store["unpriced"]], ["30", "40", "30"])
        self.assertEqual([self.net(), self.change("unidentified")], [0, 0])

    def test_204_a_bill_typed_away(self):
        self.says(204, "At worst the bill stands, and the result is −30 cr. The receipt of the bill does not help: it shows that the bill is there.")
        repair = lambda amount: {"by": [line("payable", amount, lot="bill-1")], "into": [{"as": "upkeep"}]}
        bill = event("bill", "spend", 2 * DAY, repair(50), place="aurora", party="vega", purpose="shop")
        again = lambda kind, data, *shown: {**event("again", kind, 2 * DAY, data, known=5 * DAY, corrects="bill", revision=2, place="aurora", party="vega", purpose="shop"), "evidence": list(shown)}
        found = []
        for more in ([], [again("void", {}, "note")], [again("spend", repair(5), "receipt-bill")], [again("void", {})], [again("void", {}, "receipt-bill")], [again("spend", repair(5))]):
            self.close(begins(1000), earn("s", DAY, 20, purpose="shop"), bill, *more, count("c", 7 * DAY, 1020), purposes=[purpose("shop", "standing", "earn")])
            shop = next(row for row in self.flows["purposes"] if row["id"] == "shop")
            found.append([[int(self.answer(name)[end]) // 100 for end in ("low", "value", "high")] for name in ("earned", "pays:purpose:shop")] + [[int(amount) // 100 for amount in (shop["range"]["low"], shop["result"], shop["range"]["high"])]])
        self.assertEqual(found[:3], [[[-30] * 3] * 3, [[20] * 3] * 3, [[15] * 3] * 3])
        self.assertEqual([row[:2] for row in found[3:]], [[[-30, 20, 20]] * 2] * 2 + [[[-30, 15, 15]] * 2])
        self.settles("E01", [row[2] for row in found[3:]], [[-30, 20, 20]] * 2 + [[-30, 15, 15]])

    def test_204_a_deal_typed_away(self):
        self.says(204, "The books say 200 − 100 = +100 cr. At worst the purchase stands, and it is −10 cr.")
        self.says(805, "What it took back, if it is a correction ([204]) | It is in the books again, with all that follows from it")
        plates = goods("plate", 10, 100, place="aurora")
        first, back = buy("b", DAY, "plate", 10, 210, party="vega", purpose="shop"), sell("s", 3 * DAY, "plate", 10, 200, purpose="shop")
        sold, again = sell("s", DAY, "plate", 10, 200, purpose="shop"), buy("b", 3 * DAY, "plate", 10, 210, party="vega", purpose="shop")
        gift = event("g", "use", 3 * DAY, {"goods": [goods("plate", 10)], "from": {"place": "aurora"}, "into": [{"as": "aid"}]}, place="aurora", party="vega", purpose="shop")
        found = {shown: [] for shown in ("note", "its own", "nothing")}
        for shown, said in found.items():
            for one, two, gone, left in ((first, back, first, 0), (first, back, back, 20), (sold, again, again, 0), (sold, again, sold, 20), (first, gift, gift, 20)):
                undo = event("v", "void", int(gone["effectiveMs"]), {}, known=5 * DAY, corrects=gone["id"], revision=2)
                self.close(begins(1000, plates), one, two, {**undo, "evidence": {"note": ["note"], "its own": gone["evidence"], "nothing": []}[shown]}, shelf(plate=left), purposes=[purpose("shop", "standing", "earn")])
                said.append(self.both_ways("shop"))
        ways = lambda word, low, high: (word, [low, high], [low, high])
        self.assertEqual(found.pop("note"), [ways("pays", 100, 100), ways("quiet", 0, 0)] * 2 + [ways("quiet", 0, 0)])
        open_ends = [ways("unknown", 200 - 210, high) for high in (200 - 100, 0)] * 2 + [ways("unknown", -210, 0)]
        self.settles("E62", list(found.values()), [open_ends, open_ends])

    def test_204_an_order_that_never_was(self):
        self.says(204, "What was taken back did not happen. No sum, verdict, number of deals or limit in days uses it. Only the list of corrections names it.")
        bought, undo = buy("b", DAY, "crate", 10, 60, purpose="order-1"), event("v", "void", DAY, {}, known=2 * DAY, corrects="b", revision=2)
        found = []
        for records in (["note"], []):
            self.state(begins(1000), bought, {**undo, "evidence": records}, purposes=[purpose("order-1", "order", "earn")])
            self.flows = json.loads(self.passes("flows", "journal", "policy", "--all"))
            said = self.answer("pays:purpose:order-1")
            found.append((self.verdict("order-1"), said["answer"] if said["firm"] else "unknown"))
        self.settles("E74", found, [("quiet", "quiet"), ("unknown", "unknown")])

    def test_204_a_receipt_for_a_closed_week(self):
        self.says(204, "This week shows −3 cr as a correction. The old week now reads 12 as known then and 12 − 3 = 9 as known now.")
        periods = [{"fromMs": str(first * DAY), "toMs": str((first + 7) * DAY), "knownByMs": str((first + 8) * DAY)} for first in (0, 7)]
        self.close(begins(1000), earn("s", DAY, 12), spend("late", 2 * DAY, "fuel", 3, known=9 * DAY), prior=periods[0], period=periods[1])
        prior = self.statement["result"]["prior"]
        self.assertEqual([self.change("corrections"), self.net(), prior["then"]["net"], prior["now"]["net"]], [-cr(3), 0, str(cr(12)), str(cr(9))])

    def test_206_what_is_too_old(self):
        self.says(206, "Its age is 24 − 12 = 12 hours, so it counts. A price from day 5 at 24:00 is 48 hours old, so it is stale.")
        counted = event("c", "count", 6 * DAY + 12 * HOUR, {"goods": [goods("water", 5)]}, place="aurora")
        self.close(begins(1000), buy("b", HOUR, "water", 5, 50), counted, quotes=[quote("water", "bid", 9, 5, 5 * DAY)])
        tank = next(row for row in self.statement["counts"] if row["unit"] == "item:water")
        bid = next(row for row in self.statement["values"] if row["item"] == "water")["bids"][0]
        self.assertEqual([tank["ageMs"], tank["state"], bid["ageMs"], bid["stale"]], [str(12 * HOUR), "agrees", str(48 * HOUR), True])

    def test_206_counted_after_the_end(self):
        self.says(206, "2 of them came in since the end, so 8 − 2 = 6 were there at the end.")
        late = 7 * DAY + HOUR // 12
        seen = event("c", "count", late, {"goods": [goods("water", 8)]}, place="aurora")
        self.close(begins(1000), buy("b", HOUR, "water", 6, 60), buy("more", late - 1, "water", 2, 20), seen, quotes=[quote("water", "bid", 9, 8, late)])
        [row] = [row for row in self.statement["values"] if row["item"] == "water"]
        self.assertEqual(row["units"], "6")
        self.settles("D55", [[count["state"] for count in self.statement["counts"] if count["unit"] == "item:water"], row["covered"]], [["agrees"], "6"])

    def test_316_the_most_that_promises_could_cost(self):
        self.says(316, "| Together: 3,300 + 300 + 500 | 4,100 |")
        package = [event(f"p{most}", "begin", DAY, {"as": "custody", "goods": [goods("glass", 5)], "exposed": str(cr(most))}, lot=f"package-{most}", place="hold", party="vega") for most in (3300, 300, 500)]
        self.close(begins(1000), *package)
        self.assertEqual([sum(int(row["amount"]) for row in self.notes("exposure", side="at-most")), self.net(), self.holds("provisions")], [cr(4100), 0, 0])

    def to_and_fro(self, *burnt, bought=()):
        rows = [begins(1000, goods("crate", 10, 30, place="aurora"), goods("fuel", 20, 20, place="aurora")), *bought]
        for lot, start, source, target, units, fuels in (("haul-1", DAY, "aurora", "borealis", 10, burnt[0]), ("haul-2", 2 * DAY, "borealis", "aurora", 4, burnt[1])):
            landed = {"how": "landed", "goods": [goods("crate", units)], "to": {"place": target}, "final": True}
            rows += [begin(f"{lot}-leaves", start, "run", lot, source, goods("crate", units)), fuel(f"{lot}-burns", start, fuels, lot), event(f"{lot}-lands", "yield", start + HOUR, landed, lot=lot)]
        self.close(*rows)

    def test_207_half_a_purchase(self):
        self.says(207, "The ore cost 40 cr. What came back, 100 − 60 = 40 cr, is a one-time grant.")
        back = event("restart", "collect", DAY, {"from": [{"as": "grant"}], "to": [cash(40)]}, party="game")
        self.close(begins(100), buy("b", HOUR, "ore", 10, 40), back, count("c", DAY + HOUR, 100))
        self.assertEqual([self.holds("cash"), self.holds("stock"), self.earned("grants"), self.net()], [cr(100), cr(40), cr(40), cr(40)])

    def test_304_sold_on_the_way(self):
        self.says(304, "The way home burns fuel for 4 cr more. That is the next trip. It brings home the other 3, which now cost 6 + 4 = 10 cr ([308] (2)).")
        hold = {"place": "hold:pilot-1"}
        out = [event("leaves", "begin", DAY, {"as": "run"}, lot="trip-1", place="quarry"), fuel("burns", DAY, 10, "trip-1"),
               event("lands", "yield", DAY + HOUR, {"goods": [goods("ore", 5)], "final": True, "to": hold}, lot="trip-1"),
               event("sold", "sell", DAY + 2 * HOUR, {"goods": [goods("ore", 2, 9)], "from": hold, "by": [CASH]}, place="borealis", party="vega")]
        home = [event("flies", "begin", 2 * DAY, {"as": "run", "goods": [goods("ore", 3)], "from": hold}, lot="trip-2", place="borealis"), fuel("burns-again", 2 * DAY, 4, "trip-2"),
                event("unloads", "yield", 2 * DAY + HOUR, {"how": "landed", "goods": [goods("ore", 3)], "to": {"place": "aurora"}, "final": True}, lot="trip-2")]
        self.close(begins(1000, goods("fuel", 20, 20, place="aurora")), *out, *home)
        self.assertEqual([self.earned("cost-of-sales"), self.costs("ore", place="aurora"), self.earned("freight"), self.earned("fuel")], [cr(4), [cr(10)], 0, 0])

    def test_309_a_new_policy(self):
        self.says(309, "So 21 − 13 = 8 cr are paid. The new advance is 21 cr, and 14 − 13 = 1 cr is used up. Had the ship been captured, all 14 cr would be used up that day.")
        cover = lambda name, time, lot, amount: event(name, "begin", time, {"as": "prepaid", "cash": [{"place": "treasury", "amount": str(cr(amount))}], "life": {"in": "days", "units": "7"}}, lot=lot, party="insurer")
        refund = event("refund", "collect", 2 * HOUR, {"from": [line("advance", 13, lot="policy-1")], "to": [cash(13)]}, party="insurer")
        ends = event("ends", "close", 3 * HOUR, {"into": [{"as": "premium"}]}, lot="policy-1")
        for rows, left in (([refund, ends, cover("new", 3 * HOUR, "policy-2", 21)], (100 - 14 - 8, 21, 1)), ([ends], (100 - 14, 0, 14))):
            self.close(begins(100), cover("old", HOUR, "policy-1", 14), *rows)
            self.assertEqual((self.holds("cash"), self.holds("advances"), self.earned("insurance")), tuple(cr(amount) for amount in left))

    def test_317_two_pilots_of_one_faction(self):
        self.says(317, "Nobody can tell whether the two are one hand, and Vega is `independent`, so both deals stand.", "Others bid 90 cr for 10 plates, so 210 − 90 = 120 cr are written off ([306]), and 200 − 100 − 120 = −20 cr are left.")
        kinds = [{"id": name, "kind": kind} for name, kind in {**PARTIES, "vega-1": "independent", "vega-2": "independent"}.items()]
        rows = [sell("s", DAY, "plate", 10, 200, purpose="shop", party="vega-1"), buy("b", 3 * DAY, "plate", 10, 210, purpose="shop", party="vega-2"), shelf(plate=10)]
        self.close(begins(1000, goods("plate", 10, 100, place="aurora")), *rows, purposes=[purpose("shop", "standing", "earn")], parties=kinds, quotes=[quote("plate", "bid", 9, 10, 7 * DAY), quote("plate", "ask", 11, 10, 7 * DAY)])
        self.assertEqual([self.earned("sales"), self.both_ends("pays:purpose:shop")], [cr(200), [-20, 100]])

    def test_317_bought_to_give_back(self):
        self.says(317, "what is bought with an agreement to give it back is a loan that the group gives, and the goods are not its own ([102]).", "the friend would owe 100 cr, and Lantern would hold plates of a friend.")
        pledge = event("c", "begin", DAY, {"as": "custody", "goods": [goods("plate", 10)], "exposed": "0"}, lot="pledge-1", place="aurora", party="pilot-5")
        self.close(begins(1000), pledge, event("l", "pay", DAY, {"from": [cash(100)], "to": [line("lent", 100, lot="loan-1", dueMs=str(11 * DAY))]}, party="pilot-5"), count("p", 7 * DAY, 900))
        self.assertEqual([self.net(), self.earned("sales"), self.holds("stock"), self.holds("loans"), [row["closing"] for row in self.statement["custody"]]], [0, 0, 0, cr(100), ["10"]])

    def test_317_through_a_hold(self):
        self.says(317, "Store and ship are at one station, so the plates came back: 200 − 210 = −10 cr.")
        self.says(308, "They cost 208 × 10 ÷ 20 = 104 cr, and none of it is freight.")
        hold = "hold:pilot-1"
        carry = lambda name, time, item, source, target: event(name, "move", time, {"goods": [goods(item, 10)], "from": {"place": source}, "to": {"place": target}})
        rest = {"places": [*map(place, ("treasury", "aurora", "borealis", "quarry")), {**place(hold), "kind": "ship"}], "purposes": [purpose("shop", "standing", "earn")],
                "quotes": [quote("plate", side, price, 100, day * DAY) for day in (1, 3, 7) for side, price in (("bid", 9), ("ask", 11))]}
        self.close(begins(1000, *(goods("water", 10, 100, place=there) for there in ("aurora", "quarry")), goods("fuel", 8, 8, place="aurora")),
                   carry("loads", DAY, "water", "aurora", hold), carry("unloads", DAY + HOUR, "water", hold, "borealis"),
                   begin("leaves", 2 * DAY, "run", "haul-1", "quarry", goods("water", 10)), fuel("burns", 2 * DAY, 8, "haul-1"),
                   event("lands", "yield", 2 * DAY + HOUR, {"how": "landed", "goods": [goods("water", 10)], "to": {"place": "borealis"}, "final": True}, lot="haul-1"),
                   carry("loads-again", 3 * DAY, "water", "borealis", hold), **rest)
        found = [self.earned("freight"), self.costs("water", place=hold)]
        first = begins(1000, goods("plate", 10, 100, place="aurora"))
        back = event("b", "buy", 3 * DAY, {"goods": [goods("plate", 10, 210)], "by": [CASH], "to": {"place": hold}}, place="aurora", party="vega", purpose="shop")
        self.close(first, sell("s", DAY, "plate", 10, 200, purpose="shop"), back, **rest)
        self.assertEqual([*found, self.earned("sales"), self.both_ways("shop")], [0, [cr(104)], 0, ("costs", [-10, -10], [-10, -10])])
        self.settles("E42", *self.beside_the_hold(first, carry("loads", HOUR, "plate", "aurora", hold), rest))

    def beside_the_hold(self, first, loads, rest):
        out = event("f", "sell", DAY, {"goods": [goods("plate", 10, 200)], "from": {"place": "hold:pilot-1"}, "by": [CASH]}, place="aurora", party="pilot-5", purpose="shop")
        self.close(first, loads, out, **rest)
        found = [self.both_ways("shop")]
        for spot in ("aurora", "hold:pilot-1"):
            back = event("b", "buy", 3 * DAY, {"goods": [goods("plate", 10, 210)], "by": [CASH], "to": {"place": spot}}, place="aurora", party="vega", purpose="shop")
            self.close(first, sell("s", DAY, "plate", 10, 200, purpose="shop"), {**back, "effectiveMs": None}, **rest)
            found.append(self.both_ways("shop"))
        return [found[0], found[1] == found[2], found[2][2]], [("unknown", [-10, 100], [-10, 100]), True, [-10, 100]]

    def test_308_when_goods_in_a_hold_left(self):
        self.says(308, "No record of when a ship left: its goods left when they came into the hold.")
        hold = "hold:pilot-1"
        carry = lambda name, time, source, target: event(name, "move", time, {"goods": [goods("water", 10)], "from": {"place": source}, "to": {"place": target}}, place="aurora")
        trip = [begin("leaves", 2 * DAY, "run", "haul-1", "quarry", goods("water", 10)), fuel("burns", 2 * DAY, 8, "haul-1"),
                event("lands", "yield", 2 * DAY + HOUR, {"how": "landed", "goods": [goods("water", 10)], "to": {"place": hold}, "final": True}, lot="haul-1", place="aurora")]
        first = begins(1000, *(goods("water", 10, 100, place=there) for there in ("aurora", "quarry")), goods("fuel", 8, 8, place="aurora"))
        for loaded, freight, each in ((DAY, 8, 100), (2 * DAY + 2 * HOUR, 0, 104)):
            self.close(first, carry("loads", loaded, "aurora", hold), *trip, carry("unloads", 3 * DAY, hold, "aurora"), places=[*map(place, ("treasury", "aurora", "quarry")), {**place(hold), "kind": "ship"}])
            self.assertEqual([self.earned("freight"), self.costs("water", place="aurora"), self.costs("water", place=hold)], [cr(freight), [cr(each)], [cr(each)]])

    def test_308_a_dearer_shelf(self):
        self.says(308, "So 4 cr are freight, and the crates cost 26 − 4 = 22 cr.")
        self.to_and_fro(10, 2, bought=[buy("more", DAY + 2 * HOUR, "crate", 10, 80, place="borealis")])
        self.assertEqual([self.pile("crate", place)["closing"] for place in ("aurora", "borealis")], ["4", "16"])
        self.assertEqual([self.costs("crate", place="aurora"), self.costs("crate", place="borealis"), self.earned("freight")], [[cr(22)], [cr(96)], cr(4)])

    def test_308_goods_that_come_back(self):
        self.says(308, "They arrive with 15.20 + 5 = 20.20. They had left with 4 × 3 = 12 | 12 | 22.80 | 8.20 |")
        self.to_and_fro(8, 5)
        self.assertEqual([self.pile("crate", place)["closing"] for place in ("aurora", "borealis")], ["4", "6"])
        self.assertEqual(self.pile("crate", "borealis")["cost"], str(cr("22.80")))
        self.settles("D34", [self.pile("crate")["cost"], self.earned("freight")], [str(cr(12)), cr("8.20")])

    def takes(self, *rows, **choices):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.home / "events").write_text("".join(json.dumps(row) + "\n" for row in (begins(1000), *rows)))
        (self.home / "policy").write_text(json.dumps(policy(**choices)))
        return self.gaiap("book", "events", "policy").returncode == 0

    def lasts(self, reason=None, **days):
        return self.takes(limits={**{f"{name}Ms": str(many * DAY) for name, many in days.items()}, **({"reason": reason} if reason else {})})

    def test_206_how_long_evidence_may_stay_fresh(self):
        self.says(206, "The limit of age is one day. The policy may set up to three days with a reason that is printed, and never less than one.")
        why = "Counted by hand twice a week"
        self.assertEqual([self.lasts(), self.lasts(why, fresh=3)], [True] * 2)
        self.assertEqual([self.lasts(idle=8), self.lasts(why, idle=30), self.lasts(why, idle=31)], [False, True, False])
        self.says(318, "Where a rule looks for what comes back ([308], [312], [317]) or came in late ([805]), the limit is never less than 7 days.")
        minute = {"idleMs": str(HOUR // 60)}
        self.close(begins(1000, goods("plate", 10, 100, place="aurora")), sell("s", DAY, "plate", 10, 200), buy("b", 3 * DAY, "plate", 10, 210, party="vega"), count("c", 7 * DAY, 990), limits=minute)
        round_trip = [self.net(), self.earned("sales")]
        self.settles("D45", [self.lasts(fresh=2), self.lasts(why, fresh=365), self.lasts(fresh=0), round_trip, self.one_night(limits=minute)], [False] * 3 + [[-cr(10), 0], [cr(100 + 500 - 300 - 500)] * 2])

    def test_801_found_at_the_close(self):
        self.says(801, "Until that write-down is booked, the profit is 20 cr at best and 20 − 12 = 8 cr at worst. Booked with the time of the end, it is 8 cr.")
        counted = [count("cash", 7 * DAY, 1000 - 80 + 20), event("shelf", "count", 7 * DAY, {"goods": [goods("plate", 10)]}, place="aurora")]
        rows = [begins(1000), buy("b", HOUR, "plate", 10, 80), earn("e", DAY, 20), *counted]
        booked = event("w", "impair", 7 * DAY, {"cause": "price", "goods": [goods("plate", 10, 12)]}, known=7 * DAY + HOUR, place="aurora")
        found = []
        for more in ((), (booked,)):
            self.close(*rows, *more, quotes=[quote("plate", "bid", "6.80", 10, 7 * DAY)])
            earned = self.answer("earned")
            found.append([int(earned["low"]), int(earned["high"]), self.holds("stock"), self.short("plate")])
        self.assertEqual(found, [[cr(8), cr(20), cr(80), cr(12)], [cr(8), cr(8), cr(68), 0]])

    def test_801_one_name_one_meaning(self):
        self.says(801, "5. A policy that says two things about one name, such as a party with two kinds, is refused.")
        use = {"item": "water", "place": "aurora"}
        twice = {"parties": [{"id": "vega", "kind": kind} for kind in ("independent", "related")], "purposes": [purpose("watch", "standing", aim, days=7) for aim in ("defend", "serve")],
                 "uses": [{**use, "designation": word} for word in ("supply", "sale")]}
        self.assertEqual([self.takes(**{name: rows[:1]}) for name, rows in twice.items()], [True] * 3)
        self.settles("D47", [self.takes(**{name: rows}) for name, rows in twice.items()], [False] * 3)

    def test_306_a_word_covers_what_was_used(self):
        self.says(306, 'The other 940, 940 × 3 = 2,820 cr, are printed as "price not tested".')
        week = 7 * DAY
        rows = [begins(1000, goods("plate", 1060, 3180, place="aurora"))]
        rows += [use(f"u{number}", number * week + DAY, "plate", units, "supplies") for number, units in enumerate((20, 30, 10))]
        self.close(*rows, uses=[{"item": "plate", "place": "aurora", "designation": "supply"}], quotes=[quote("plate", "bid", 1, 50, 3 * week - HOUR)],
                   period={"fromMs": str(2 * week), "toMs": str(3 * week), "knownByMs": str(3 * week + DAY)})
        [row] = [row for row in self.statement["values"] if row["item"] == "plate"]
        self.assertEqual([row["units"], row["cost"]], ["1000", str(cr(3000))])
        self.settles("D37", row["untested"], "940")

    def test_306_what_is_carried_away_and_sold(self):
        self.says(306, "it would still be 60. Had Borealis used up 40 of them, it would be 60 + 40 = 100.")
        week, left = 7 * DAY, []
        for there in (0, 40):
            rows = [begins(1000, goods("plate", 1560, 4680, place="aurora"))]
            rows += [use(f"u{number}", number * week + DAY, "plate", units, "supplies") for number, units in enumerate((20, 30, 10))]
            rows += [begin("out", 2 * week + 2 * DAY, "run", "haul-1", "aurora", goods("plate", 500)), event("in", "yield", 2 * week + 3 * DAY, {"how": "landed", "goods": [goods("plate", 500)], "to": {"place": "borealis"}, "final": True}, lot="haul-1")]
            rows += [use("there", 2 * week + 4 * DAY, "plate", there, "supplies", place="borealis")] if there else []
            rows += [sell("sold", 2 * week + 5 * DAY, "plate", 500 - there, 2000, place="borealis")]
            self.close(*rows, uses=[{"item": "plate", "place": "aurora", "designation": "supply"}], period={"fromMs": str(2 * week), "toMs": str(3 * week), "knownByMs": str(3 * week + DAY)})
            [row] = [row for row in self.statement["values"] if row["item"] == "plate"]
            self.assertEqual(row["units"], "1000")
            left.append(row["untested"])
        self.settles("D56", left, ["940", "900"])

    def short(self, item):
        return sum(int(row["amount"]) for row in self.statement["doubts"] if (row["kind"], row["item"]) == ("impairment-indicated", item))

    def test_306_what_bids_would_bring(self):
        self.says(306, "Write off 48 − 36 = 12. Carry 80 − 12 = 68, of which 32 are not tested.")
        self.close(begins(1000), buy("b", HOUR, "plate", 10, 80), quotes=[quote("plate", "bid", 6, 6, 6 * DAY)])
        [row] = [row for row in self.statement["values"] if row["item"] == "plate"]
        self.assertEqual([self.short("plate"), row["covered"], row["untested"], row["untestedCost"]], [cr(12), "6", "4", str(cr(32))])

    def test_306_the_same_bids_take_nothing_twice(self):
        self.says(306, "Tested again with the same bids: 48 − 36 − 12 = 0, so nothing more is written off.")
        written = event("w", "impair", 6 * DAY, {"cause": "price", "goods": [goods("plate", 6, 12)]}, place="aurora")
        self.close(begins(1000), buy("b", HOUR, "plate", 10, 80), written, quotes=[quote("plate", "bid", 6, 6, 6 * DAY)])
        self.assertEqual([self.holds("stock"), self.earned("impairment")], [cr(68), cr(12)])
        self.settles("D57", self.short("plate"), 0)

    def test_306_a_bid_less_the_fee(self):
        self.says(306, "If nobody stated the rate of a fee or tax, take what the last own sale there paid.")
        rows = [begins(1000), buy("b", HOUR, "plate", 11, 88), sell("s", DAY, "plate", 1, 10, line("fee", "0.50"))]
        self.close(*rows, quotes=[quote("plate", "bid", "8.20", 10, 6 * DAY)])
        self.settles("D53", self.short("plate"), cr(80) - (cr(82) - cr("4.10")))

    def test_306_dear_and_cheap(self):
        self.says(306, "The ore at Aurora is dearer and comes first: 100 − 10 × 6 = 40 cr are written off.")
        self.close(begins(1000), buy("a", HOUR, "ore", 10, 100), buy("q", HOUR, "ore", 90, 100, place="quarry"), quotes=[quote("ore", "bid", 6, 10, 6 * DAY)])
        self.settles("D54", self.short("ore"), cr(100 - 10 * 6))

    def test_306_a_bid_elsewhere(self):
        self.says(306, "If nobody knows what the way costs, they bring \"at most\" 90 − 4.50 = 85.50 cr, and nothing is written off.")
        self.close(begins(1000, goods("plate", 10, 80, place="quarry"), goods("gas", 4, 8, place="aurora")), sell("s", DAY, "gas", 4, 20, line("fee", 1), party="kestrel"),
                   quotes=[quote("plate", "bid", 9, 10, 7 * DAY)])
        [row] = [row for row in self.statement["values"] if row["item"] == "plate"]
        self.assertEqual((row["brings"], row["charges"], row["atMost"], row["impairment"]), (str(cr("85.50")), str(cr("4.50")), True, "0"))

    def test_306_two_bids_nearly_as_good(self):
        self.says(306, "Each takes the best bids that are left.")
        self.says(103, 'A test such as "at least a tenth" multiplies whole amounts.')
        self.close(begins(1000, goods("plate", 1000, 7000, place="quarry"), goods("gas", 10, 10, place="quarry")), sell("s", DAY, "gas", 10, 100, line("fee", 10), place="quarry", party="kestrel"),
                   quotes=[quote("plate", "bid", price, 1000, 6 * DAY, place) for price, place in (("7.18", "quarry"), ("6.46", "borealis"))])
        self.settles("E64", self.short("plate"), cr(7000) - (cr(7180) - cr(718)))

    def test_403_a_bargain_hunter(self):
        self.says(403, "Half of that is 4.50 cr, so the bid is no price, and the price of the plates stays untested ([306]).", "If none was known, the bid counts.")
        bid, ask, week = quote("plate", "bid", "0.10", 1000, 6 * DAY), quote("plate", "ask", 9, 50, 6 * DAY), 7 * DAY
        cheap, far = quote("plate", "ask", "0.20", 1, 6 * DAY, "quarry"), quote("plate", "ask", "0.20", 1000, 6 * DAY, "quarry")
        late, old = quote("plate", "ask", 9, 50, 6 * DAY + HOUR), quote("plate", "ask", 9, 50, 5 * DAY - HOUR)
        found = []
        for quotes in ([bid], [bid, ask], [bid, cheap, ask], [bid, far, ask], [bid, far], [bid, late], [bid, old], [quote("plate", "bid", "4.50", 10, 6 * DAY), ask], [quote("plate", "bid", "4.49", 10, 6 * DAY), ask]):
            self.close(begins(1000), buy("b", HOUR, "plate", 10, 80), quotes=quotes)
            [row] = [row for row in self.statement["values"] if row["item"] == "plate"]
            found.append((self.short("plate"), row["untested"]))
        counts, hopes = (cr(80 - 1), "0"), (0, "10")
        self.assertEqual(found, [counts, hopes, hopes, hopes, counts, counts, counts, (cr(80 - 45), "0"), hopes])

    def test_403_what_others_paid(self):
        self.says(403, "The price that Vega paid gives 10 × 8.50 − 80 = +5 cr as well, so the purpose `pays`.", "Had the plates cost 100 cr and stayed on the shelf, 100 − 85 = 15 cr would be written off.")
        look, seen = 2 * DAY, []
        bargain, ask, paid = quote("plate", "bid", "0.10", 1000, look), quote("plate", "ask", 9, 50, look), quote("plate", "bid", "8.50", 30, look)
        for quotes in ([bargain, ask], [bargain, ask, paid]):
            self.close(begins(1000), buy("b", HOUR, "plate", 10, 80), sell("s", look, "plate", 10, 85, party="pilot-5", purpose="trade"), count("c", 7 * DAY, 1000 - 80 + 85),
                       purposes=[purpose("trade", "standing", "earn")], quotes=quotes)
            seen.append(self.verdict("trade"))
        self.assertEqual(seen, ["unknown", "pays"])
        self.close(begins(1000), buy("b", HOUR, "plate", 10, 100), quotes=[{**row, "atMs": str(7 * DAY)} for row in (bargain, ask, paid)])
        self.assertEqual(self.short("plate"), cr(100 - 85))

    def test_306_a_job_is_tested_like_its_product(self):
        self.says(306, "That leaves 60 − 5 = 55 cr, and 70 − 55 = 15 cr are written off now, not when the plates are sold.", "42 cr they cost, and 42 − 33 = 9 cr are written off.")
        terms = {"as": "job", "goods": [goods("ore", 35)], "from": {"place": "foundry"}, "makes": [goods("plate", 10)], "committed": str(cr(5))}
        run = event("run", "use", DAY + HOUR, {"goods": [goods("ore", 35)], "from": {"lot": "job-1"}}, lot="job-1")
        off = []
        for depth in (10, 6):
            self.close(begins(1000), buy("b", HOUR, "ore", 35, 70, place="foundry"), event("j", "begin", DAY, terms, lot="job-1", place="foundry"), run,
                       quotes=[quote("plate", "bid", 6, depth, 6 * DAY, "foundry")])
            self.assertEqual(self.holds("work-in-progress") + self.earned("impairment"), cr(70))
            off.append(self.short("plate"))
        self.settles("D40", off, [cr(15), cr(9)])

    def test_306_for_use_in_a_job(self):
        self.says(306, 'The other 80 stand for 300 × 80 ÷ 100 = 240 cr, printed as "price not tested".')
        week = 7 * DAY
        terms = {"as": "job", "goods": [goods("ore", 100)], "from": {"place": "aurora"}, "makes": [goods("plate", 100)]}
        rows = [begins(1000, goods("plate", 100, 300, place="aurora")), *(use(f"u{number}", number * week + DAY, "plate", units, "supplies") for number, units in enumerate((20, 30, 10)))]
        rows += [buy("b", 2 * week + 2 * DAY, "ore", 100, 300), event("j", "begin", 2 * week + 3 * DAY, terms, lot="job-1", place="aurora"),
                 event("run", "use", 2 * week + 4 * DAY, {"goods": [goods("ore", 100)], "from": {"lot": "job-1"}}, lot="job-1")]
        self.close(*rows, uses=[{"item": "plate", "place": "aurora", "designation": "supply"}], period={"fromMs": str(2 * week), "toMs": str(3 * week), "knownByMs": str(3 * week + DAY)})
        self.assertEqual([self.holds("work-in-progress"), self.pile("plate")["closing"]], [cr(300), "40"])
        self.settles("D85", sum(int(row["amount"]) for row in self.statement["doubts"] if (row["kind"], row["lot"]) == ("price-not-tested", "job-1")), cr(240))

    def test_306_a_ship_to_keep(self):
        self.says(306, "What the group builds to keep, such as a ship, is no such job but under construction ([307] (1)).")
        for word, line, open_items in (("build", "plant", 0), ("job", "work-in-progress", 1)):
            terms = {"as": word, "goods": [goods("ore", 100)], "from": {"place": "aurora"}, "makes": [goods("hauler", 1)]}
            self.close(begins(1000), buy("b", HOUR, "ore", 100, 300), event("j", "begin", DAY, terms, lot="hull-1", place="aurora"),
                       event("run", "use", 2 * DAY, {"goods": [goods("ore", 100)], "from": {"lot": "hull-1"}}, lot="hull-1"), on_the_list("hull-1", "hauler"))
            self.assertEqual([self.holds(line), len([row for row in self.statement["doubts"] if row["lot"] == "hull-1"])], [cr(300), open_items])

    def test_317_who_buys_and_sells(self):
        self.says(317, "The report prints Vega with both sums, 200 and 200, and the independent prices beside them.")
        deals = [begins(1000, goods("plate", 10, 100, place="aurora")), sell("s", DAY, "plate", 10, 200)]
        told = []
        for party in ("vega", "kestrel"):
            self.close(*deals, buy("b", 2 * DAY, "crate", 10, 200, party=party))
            self.assertEqual([self.holds("cash"), self.net()], [cr(1000), cr(100)])
            told.append([(note["kind"], note["side"]) for note in self.statement["notes"]])
        self.settles("D39", told[0] != told[1], True)

    def test_318_a_far_date_and_a_cent_a_week(self):
        self.says(318, "After day 31 + 7 = 38 the limit is past, and the 100 cr become a cost.", "A cent a week keeps no claim alive.")
        past = []
        for due, paid in ((None, ()), (300, ()), (None, range(8, 60, 7))):
            terms = {"as": "lent", **({"dueMs": str(due * DAY)} if due else {})}
            rows = [begins(1000), event("lend", "pay", DAY, {"from": [cash(100)], "to": [terms]}, lot="loan-1", party="pilot-5")]
            rows += [event(f"p{day}", "collect", day * DAY, {"from": [{"as": "lent", "lot": "loan-1"}], "to": [cash("0.01")]}, party="pilot-5") for day in paid]
            self.close(*rows, days=60)
            [row] = [row for row in self.statement["open"] if row["lot"] == "loan-1"]
            past.append(row["past"])
        self.assertTrue(past.pop(0))
        self.settles("D36", past, [True, True])

    def test_318_a_loan_that_pays_a_loan(self):
        self.says(318, "In fact 100 − 100 = 0 cr have come back, so the new claim is as old as the first loan.")
        def lend(name, day, lot):
            return event(name, "pay", day * DAY, {"from": [cash(100)], "to": [{"as": "lent"}]}, lot=lot, party="pilot-5")
        back = event("back", "collect", 6 * DAY, {"from": [{"as": "lent", "lot": "loan-1"}], "to": [cash(100)]}, party="pilot-5")
        self.close(begins(1000), lend("first", 1, "loan-1"), back, lend("again", 7, "loan-2"), days=12)
        [row] = [row for row in self.statement["open"] if row["lot"] == "loan-2"]
        self.settles("D48", row["past"], True)

    def test_310_the_owner_of_a_station_insures_its_freight(self):
        self.says(310, "| Result: 25 + 6 − 200 | −169 |", "| Later Kestrel pays its debt ([316] (5)): 200 + 100 | 300 |")
        posted = [begins(1000), earn("fee", DAY, 25), event("cover", "begin", DAY, {"as": "contract", "exposed": str(cr(200))}, lot="freight-1", party="vega")]
        lost = [event("done", "close", 3 * DAY, {}, lot="freight-1"), earn("premium", 3 * DAY, 6), spend("paid", 3 * DAY, "credit", 200, party="vega")]
        back = event("debt", "collect", 5 * DAY, {"from": [{"as": "recovery"}], "to": [cash(300)]}, party="kestrel")
        found = []
        for rows in (posted, posted + lost, posted + lost + [back]):
            self.close(*rows)
            found.append((sum(int(row["amount"]) for row in self.notes("exposure", side="at-most")), self.net()))
        self.assertEqual(found, [(cr(200), cr(25)), (0, -cr(169)), (0, cr(131))])

    def test_602_what_repeats(self):
        self.says(602, "| Ships lost | 40, 0, 35 | 55 | 5.50 | Repeats: 2 of 3 |", "| Insurance received | 0, 0, 30 | 25 | 2.50 | One-time: 1 of 3 |")
        rows, week = [begins(1000, goods("crate", 130, 130, place="aurora"))], 7 * DAY
        for number, units in enumerate((40, 0, 35, 55)):
            rows += [event(f"l{number}", "lose", number * week + DAY, {"cause": "raid", "goods": [goods("crate", units)]}, place="aurora")] if units else []
        for number, amount in ((2, 30), (3, 25)):
            rows.append(event(f"i{number}", "collect", number * week + 2 * DAY, {"from": [{"as": "recovery"}], "to": [cash(amount)]}, party="insurer"))
        self.close(*rows, period={"fromMs": str(3 * week), "toMs": str(4 * week), "knownByMs": str(4 * week + DAY)})
        lines = {row["line"]: (row["amount"], row["repeats"]) for row in self.statement["performance"]}
        self.assertEqual(lines, {"casualties": (str(cr(55)), True), "recoveries": (str(cr(25)), False)})

    def test_602_another_loss_every_week(self):
        self.says(602, "| A raid, a fine, missing goods, and now a write-off | 50, 50, 50 | 50 | 5 | Repeat together: 3 of 3 |")
        week, crates = 7 * DAY, lambda units: [goods("crate", units)]
        rows = [begins(1000, goods("crate", 200, 200, place="aurora")), event("raid", "lose", DAY, {"cause": "raid", "goods": crates(50)}, place="aurora"),
                spend("fine", week + DAY, "penalty", 50), event("gone", "lose", 2 * week + DAY, {"cause": "shrinkage", "goods": crates(50)}, place="aurora"),
                event("off", "impair", 3 * week + DAY, {"cause": "price", "goods": [goods("crate", 100, 50)]}, place="aurora")]
        self.close(*rows, period={"fromMs": str(3 * week), "toMs": str(4 * week), "knownByMs": str(4 * week + DAY)})
        [row] = [row for row in self.statement["performance"] if row["line"] == "impairment"]
        self.assertEqual(row["amount"], str(cr(50)))
        self.settles("D73", [row["repeats"], int(self.answer("repeats")["value"])], [True, -cr(50)])

    def test_316_a_promise_whose_worst_cost_nobody_stated(self):
        self.says(316, "Where nothing limits it, or nobody stated it, say so beside the sum.")
        glass = {"as": "custody", "goods": [goods("glass", 5)]}
        self.close(begins(1000), event("open", "begin", HOUR, glass, place="aurora", lot="package-1", party="vega"),
                   event("covered", "begin", HOUR, {**glass, "exposed": str(cr(500))}, place="aurora", lot="package-2", party="vega"))
        rows = [note for note in self.statement["notes"] if note["kind"] == "exposure"]
        self.assertEqual([(row["amount"], row["entries"]) for row in rows if row["amount"]], [(str(cr(500)), ["covered"])])
        self.settles("D33", any("open" in row["entries"] for row in rows), True)

    def test_602_what_a_place_ties_up(self):
        self.says(602, "| Aurora | 40 | 2,000 | 40 × 100 ÷ 2,000 = 2 |", "| Borealis | 15 | 300 | 15 × 100 ÷ 300 = 5 |")
        self.close(begins(1000, goods("plate", 206, 2060, place="aurora"), goods("plate", 31, 310, place="borealis")),
                   sell("a", DAY, "plate", 6, 100), sell("b", DAY, "plate", 1, 25, place="borealis"))
        rows = {row["id"]: (row["net"], row["holds"]) for row in self.statement["places"]}
        self.assertEqual([rows["aurora"], rows["borealis"]], [(str(cr(40)), str(cr(2000))), (str(cr(15)), str(cr(300)))])

    def test_602_an_empty_shelf(self):
        self.says(602, "On average it was 1,000 × 9 ÷ 10 = 900 cr")
        self.close(begins(1000, goods("crate", 100, 1000, place="borealis")), sell("s", 9 * DAY, "crate", 100, 1018, place="borealis"), days=10)
        row, = (row for row in self.statement["places"] if row["id"] == "borealis")
        self.assertEqual((row["net"], row["holds"]), (str(cr(18)), "0"))
        self.settles("D61", row.get("average"), str(cr(900)))

    def test_602_what_a_purpose_ties_up(self):
        self.says(602, "20 × 100 ÷ (160 + 40) = 10 cr and 18 × 100 ÷ 90 = 20 cr", "On average it was 1,000 × 9 ÷ 10 = 900 cr")
        works = [purpose(name, "standing", "earn") for name in ("trade-loop", "guest-water")]
        ties = lambda name: next(row for row in self.flows["purposes"] if row["id"] == name).get("average")
        hauler = event("h", "buy", 0, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": str(cr(160))}], "by": [CASH]}, place="aurora", party="vega", purpose="trade-loop")
        self.close(begins(1000), hauler, buy("c", 0, "crate", 20, 40, purpose="trade-loop"), buy("w", 0, "water", 9, 90, purpose="guest-water"),
                   earn("t", DAY, 20, purpose="trade-loop"), earn("g", DAY, 18, purpose="guest-water"), purposes=works)
        week = [ties("trade-loop"), ties("guest-water")]
        self.close(begins(1000), buy("c", 0, "crate", 100, 1000, place="borealis", purpose="trade-loop"), sell("s", 9 * DAY, "crate", 100, 1018, place="borealis", purpose="trade-loop"), days=10, purposes=works)
        self.settles("E45", [*week, ties("trade-loop")], [str(cr(amount)) for amount in (160 + 40, 90, 900)])

    def test_602_a_cent_makes_nothing_repeat(self):
        self.says(602, "| Support | 0.01, 0.01, 0 | 100 | 10 | One-time: 0 of 3 |")
        rows, week = [begins(1000)], 7 * DAY
        for number, amount in ((0, "0.01"), (1, "0.01"), (3, 100)):
            rows.append(event(f"g{number}", "collect", number * week + DAY, {"from": [{"as": "support"}], "to": [cash(amount)]}, party="reserve"))
        self.close(*rows, period={"fromMs": str(3 * week), "toMs": str(4 * week), "knownByMs": str(4 * week + DAY)})
        [row] = self.statement["performance"]
        self.assertEqual([row["line"], row["amount"], row["repeatsBy"]], ["support", str(cr(100)), "history"])
        self.settles("D35", row["repeats"], False)

    def test_806_a_report_for_each_day(self):
        self.says(806, "each of them is at least 7 days long")
        fines = [spend(f"p{number}", time, "penalty", amount) for number, (time, amount) in enumerate(((3 * DAY, 40), (17 * DAY, 35), (21 * DAY + HOUR, 55)))]
        eaten = [use(f"u{number}", (number * 7 + 3) * DAY, "plate", units, "supplies") for number, units in enumerate((20, 30, 10))]
        self.close(begins(1000, goods("plate", 1060, 3180, place="aurora")), *fines, *eaten, uses=[{"item": "plate", "place": "aurora", "designation": "supply"}],
                   period={"fromMs": str(21 * DAY), "toMs": str(22 * DAY), "knownByMs": str(23 * DAY)})
        [line], [pile] = self.statement["performance"], self.statement["values"]
        self.assertEqual([line["line"], line["amount"], line["repeatsBy"], pile["units"]], ["penalties", str(cr(55)), "history", "1000"])
        still = [row["amount"] for row in self.flows["findings"] if row["kind"] == "still-stock"]
        self.settles("D62", [line["repeats"], pile["untested"], still], [True, "940", [str(cr(2820))]])

    def test_403_gravel_takes_no_cost(self):
        self.says("403.1", "| A trip that also brings gravel | 50 | 10 crystals worth 100 | 40 gravel | Crystals 50. The gravel is unpriced |")
        self.trip(goods("crystal", 10), goods("gravel", 40), quotes=[quote("crystal", "bid", 10, 10, HOUR)])
        self.assertEqual(self.costs("crystal", "gravel"), [cr(50), 0])
        self.assertEqual([self.pile(item, "foundry")["unpriced"] for item in ("crystal", "gravel")], ["0", "40"])

    def test_403_bids_reach_for_four_pearls(self):
        self.says("403.1", "Pearls 40 + 10 × 6 ÷ 50 = 41.20 and gravel 10 × 44 ÷ 50 = 8.80 |")
        self.trip(goods("pearl", 10), goods("gravel", 44), quotes=[quote("pearl", "bid", 10, 4, HOUR)])
        self.assertEqual(self.costs("pearl", "gravel"), [4120, 880])

    def test_403_own_goods_on_board(self):
        self.says("403.1", "| 12 | 10 lamps worth 80 | 20 crates that cost 40 | 12 × 80 ÷ 120 = 8 and 12 × 40 ÷ 120 = 4 |")
        loaded = [goods("lamp", 10), goods("crate", 20)]
        shelf = [goods(name, units, amount, place="aurora") for name, units, amount in (("lamp", 10, 50), ("crate", 20, 40), ("fuel", 6, 12))]
        lands_here = event("land", "yield", 2 * HOUR, {"how": "landed", "goods": loaded, "final": True, "to": {"place": "borealis"}}, lot="trip-1")
        self.close(begins(1000, *shelf), begin("go", HOUR, "run", "trip-1", "aurora", *loaded), fuel("burn", HOUR, 6, "trip-1"), lands_here, quotes=[quote("lamp", "bid", 8, 10, HOUR, "borealis")])
        self.assertEqual(self.costs("lamp", "crate", place="borealis"), [cr(50 + 8), cr(40 + 4)])

    def test_403_what_the_issuer_thinks_is_no_price(self):
        self.says("403.1", "What the issuer thinks a thing is worth is no price.")
        both = lambda **worth: event("b", "buy", HOUR, {"goods": [goods("ore", 24, **worth), goods("gas", 16, **worth)], "by": [cash(50)]}, place="aurora", party="vega")
        self.assertTrue(self.takes(both()))
        self.settles("D43", self.takes(both(weight="1")), False)

    def test_602_friends_and_strangers_beside_each_line(self):
        self.says(602, "Show dealings with related and unknown parties on rows of their own below each line ([317]).")
        sales = [sell(f"s-{party}", DAY, "plate", units, 10 * units, party=party) for party, units in (("pilot-5", 6), ("stranger-1", 2), ("vega", 4))]
        self.close(begins(1000, goods("plate", 12, 60, place="aurora")), *sales, count("c", 7 * DAY, 1120))
        found = {row["line"]: [int(row[name]) for name in ("amount", "related", "unknown")] for row in self.statement["performance"]}
        self.assertEqual(found, {"sales": [cr(120), cr(60), cr(20)], "cost-of-sales": [cr(60), cr(30), cr(10)]})

    def test_602_three_answers(self):
        self.says(602, "it is 12 − 5 = 7 cr", "it is 12 − 20 + 6 = −2 cr. The three answers are yes, yes, no.")
        grant = event("g", "collect", DAY, {"from": [{"as": "grant"}], "to": [cash(5)]}, party="reserve")
        self.close(begins(1000), buy("b", HOUR, "plate", 4, 6), sell("s", DAY, "plate", 4, 20, party="pilot-5"), grant, spend("f", DAY, "fuel", 7))
        self.assertEqual([self.net(), self.net("repeatable"), self.net("withoutFriends")], [cr(12), cr(7), -cr(2)])
        self.assertEqual([self.answer(name)["answer"] for name in ("earned", "repeats", "without-friends")], ["yes", "yes", "no"])

    def test_602_old_stock_for_a_friend(self):
        self.says(602, "The third answer takes it out, but the 80 − 10 = 70 cr that the plates had lost stay a loss. If others bid 1 cr each for only 4 of them, 4 × 8 − 4 × 1 = 28 cr stay. If nobody else bids, nothing stays.")
        found = []
        for wanted in (20, 4, 0):
            bids = [quote("plate", "bid", 1, wanted, DAY)] if wanted else []
            self.close(begins(100, goods("plate", 10, 80, place="aurora")), sell("s", DAY, "plate", 10, 80, party="pilot-5"), count("c", 7 * DAY, 180), quotes=[*bids, quote("plate", "ask", "1.90", 20, DAY)])
            self.assertEqual(self.net(), 0)
            found.append(self.net("withoutFriends"))
        self.settles("D05", found, [-cr(80 - 10), -cr(4 * 8 - 4 * 1), 0])

    def test_602_nobody_else_offers_it(self):
        self.says(602, "If nobody else offers it, the third answer is open.")
        found = []
        for given in (False, True):
            self.favor("pilot-5", given=given)
            found.append((self.statement["result"]["withoutFriends"], *((self.answer(name)["atLow"], self.answer(name)["atHigh"]) for name in ("without-friends", "earned"))))
        self.assertEqual(found, [(None, ("no", "yes"), ("yes", "yes"))] * 2)

    def test_604_changes_in_net_assets(self):
        self.says(604, "| Closing: 200 + 12 − 3 − 2 | 207 |")
        periods = [{"fromMs": str(first * DAY), "toMs": str((first + 7) * DAY), "knownByMs": str((first + 8) * DAY)} for first in (0, 7)]
        gone = event("gone", "gap", 10 * DAY, {"how": "missing", "cash": [{"place": "treasury", "amount": str(cr(2))}]})
        self.close(begins(100, goods("water", 10, 100, place="aurora")), spend("late", DAY, "fuel", 3, known=9 * DAY), earn("guests", 9 * DAY, 52), use("water", 9 * DAY, "water", 4, "supplies"), gone,
                   prior=periods[0], period=periods[1])
        names = ("opening", "contributed", "distributed", "result", "corrections", "unidentified", "closing")
        self.assertEqual([self.change(name) for name in names], [cr(200), 0, 0, cr(12), -cr(3), -cr(2), cr(207)])

    def test_606_sixteen_lists(self):
        self.says(606, "A list with nothing in it says \"none\", so that a reader can tell empty from forgotten.")
        self.close(begins(1000))
        lists = re.findall(r"^\| ([A-Z][a-z ]+) \| .* \| \[", section(606), re.M)
        self.assertEqual([row["about"] for row in self.statement["lists"]], [name.lower().replace(" ", "-") for name in lists])
        self.assertEqual({row["about"]: row["says"] for row in self.statement["lists"]}["withheld"], "none")

    def test_607_an_insurance_claim_past_its_date(self):
        self.says(607, "A claim that is only noted counts too, such as one against an insurer ([309]).")
        ship = {"lot": "ship-1", "item": "hauler", "amount": str(cr(80))}
        lost = [event("start", "open", 0, {"balances": [cash(1000)], "plant": [ship]}), event("x", "lose", DAY, {"cause": "raid", "plant": [{"lot": "ship-1"}]})]
        claim = lambda day: event("c", "begin", DAY + HOUR, {"as": "claim", "claimed": str(cr(60)), "dueMs": str(day * DAY)}, lot="claim-1", party="insurer")
        waits = []
        for day in (9, 3):
            self.close(*lost, claim(day))
            waits.append("claim-1" in [row["lot"] for row in self.flows["findings"]])
        self.assertFalse(waits[0])
        self.settles("D28", waits[1], True)

    def test_607_a_sale_without_a_time_is_not_quiet(self):
        self.says(607, 'A{{"Could a gap change<br/>the answer below? 805"}}\n  A -- yes --> U["unknown"]\n  A -- no --> Q{{"Did anything happen')
        self.close(begins(1000), {**earn("undated", DAY, 7, purpose="shop"), "effectiveMs": None}, purposes=[purpose("shop", "standing", "earn"), purpose("still", "standing", "earn")])
        self.assertEqual(self.verdict("still"), "quiet")
        self.settles("D30", self.verdict("shop"), "unknown")

    def test_607_where_everything_went(self):
        self.says(607, "300 + 60 + 5 = 365. Ended: 40 + 57 + 11 = 108. Held: 365 − 108 = 257.", "| 42 + 35 + 20 + 11 = 108 | 60 + 5 = 65 cr | 19 | |")
        stock = [goods("water", 4, 40, place="aurora"), goods("fuel", 35, 35, place="borealis"), goods("fuel", 20, 20, place="quarry"), goods("ore", 11, 11, place="aurora")]
        rows = [begins(300 - 40 - 55 - 11, *stock), sell("s", DAY, "water", 4, 60, line("fee", 2), purpose="guest-water"),
                use("f1", 2 * DAY, "fuel", 35, "fuel", place="borealis", purpose="borealis-run"), use("f2", 3 * DAY, "fuel", 20, "fuel", place="quarry", purpose="quarry-watch"),
                event("x", "lose", 4 * DAY, {"cause": "decay", "goods": [goods("ore", 11)]}, place="aurora"),
                event("g", "collect", 4 * DAY, {"from": [{"as": "support"}], "to": [cash(5)]}, party="reserve"),
                result("guest-water", DAY, "guests", 4), result("borealis-run", 2 * DAY, "crates", 20), result("quarry-watch", 3 * DAY, "days", 3),
                *(hours(f"h{name}", 5 * DAY, purpose=name, work=amount) for name, amount in (("guest-water", 2), ("borealis-run", 5), ("quarry-watch", 12)))]
        self.close(*rows, purposes=[purpose("guest-water", "standing", "earn", guests=4), purpose("borealis-run", "order", "move", crates=20), purpose("quarry-watch", "standing", "defend", days=7)])
        self.assertEqual(self.ends(), {"held": cr(257), "sold": cr(40), "used": cr(57), "lost": cr(11)})
        self.assertEqual({row["id"]: (row["cost"], row["revenue"]) for row in self.statement["purposes"]},
                         {"guest-water": (str(cr(42)), str(cr(60))), "borealis-run": (str(cr(35)), "0"), "quarry-watch": (str(cr(20)), "0"), None: (str(cr(11)), str(cr(5)))})
        self.assertEqual([self.verdict(name) for name in ("guest-water", "borealis-run", "quarry-watch", "unassigned")], ["pays", "serves", "costs", "unknown"])
        self.assertEqual(sum(int(row["fullMs"]) for row in self.flows["purposes"]), 19 * HOUR)
        self.assertEqual({(row["purpose"], row["amount"]) for row in self.flows["findings"]}, {("quarry-watch", str(cr(20))), (None, str(cr(11)))})
        self.says(602, "| Aurora | 60 | 42 + 11 = 53 | 60 − 53 = 7 |", "| Together | 65 | 108 | 65 − 108 = −43 |")
        self.assertEqual(self.cut("place"), {"aurora": cr(7), "borealis": -cr(35), "quarry": -cr(20), None: cr(5)})
        self.assertEqual([sum(self.cut(name).values()) for name in ("place", "item", "purpose", "actor", "party")], [self.net()] * 5)
        cuts = {cut["by"]: cut["rows"] for cut in self.flows["cuts"]}
        [table] = re.findall(r"^\| The week of \[607\], cut by place .*?\n\n", section(602), re.M | re.S)
        for name, title in (("aurora", "Aurora"), ("borealis", "Borealis"), ("quarry", "Quarry"), (None, "No place recorded")):
            [row] = [row for row in cuts["place"] if row["id"] == name]
            back, used, left = (int(row["back"]), int(row["used"]) + int(row["lost"]), int(row["result"]))
            [cells] = re.findall(rf"^\| {title} \| (.*) \|$", table, re.M)
            self.assertEqual([cr(re.split(" = ", cell)[-1].replace("−", "-")) for cell in cells.split(" | ")], [back, used, left])
        self.assertEqual({by: sum(int(row["result"]) for row in rows) for by, rows in cuts.items()}, dict.fromkeys(("place", "pilot", "item", "party"), self.net()))

    def order(self, left, hold):
        water = (20 + left) // 10
        waits = hold(goods("water", water - 2))
        rows = [begins(1000), buy("b", HOUR, "water", water, 20 + left), buy("fuel", HOUR, "fuel", 25, 25), waits,
                sell("s", DAY, "water", 2, 30, purpose="water-order"), use("f", 2 * DAY, "fuel", 25, "fuel", purpose="water-order"), inside(waits["at"]["lot"], "water", water - 2)]
        self.close(*rows, purposes=[purpose("water-order", "order", "earn")])
        return self.verdict("water-order")

    def test_607_an_order_that_can_still_pay(self):
        self.says(607, "20 × (30 − 20) ÷ 20 = 10 cr, and the verdict is `costs`", "That covers the 15, so it is `unfinished`")
        job = lambda stock: begin("o", 3 * HOUR, "job", "job-1", "aurora", stock, purpose="water-order")
        self.assertEqual([self.order(left, job) for left in (40, 20)], ["unfinished", "costs"])

    def test_607_an_order_that_has_only_begun(self):
        self.says(607, "With nothing sold yet it is enough that it holds something or has used no credits.")
        self.close(begins(1000), buy("b", HOUR, "ore", 10, 40, place="foundry"), begin("o", DAY, "job", "job-1", "foundry", goods("ore", 10), purpose="crate-order"), inside("job-1", "ore", 10),
                   purposes=[purpose("crate-order", "order", "earn"), purpose("still", "standing", "earn")])
        self.assertEqual([self.verdict("crate-order"), self.verdict("still")], ["unfinished", "quiet"])
        self.settles("D31", [self.answer(f"pays:purpose:{name}")["answer"] == "quiet" for name in ("crate-order", "still")], [False, True])

    def second_week(self, level, aim, *rows, **goals):
        self.close(begins(1000), *rows, period={"fromMs": str(7 * DAY), "toMs": str(14 * DAY), "knownByMs": str(15 * DAY)}, purposes=[purpose("haul", level, aim, **goals)])
        return self.verdict("haul")

    def test_607_an_order_over_two_weeks(self):
        self.says(607, "An order or a project begins with its first entry, or with its approval ([1001]) if that came first. It is judged by all it used, brought back and reached since then", "All of it is 130 − 100 − 40 = −10 cr, and the verdict is `costs`")
        rows = [buy("b", DAY, "crate", 10, 100, purpose="haul"), spend("f", 2 * DAY, "fee", 40, purpose="haul"), sell("s", 8 * DAY, "crate", 10, 130, purpose="haul")]
        self.assertEqual(self.second_week("standing", "earn", *rows), "pays")
        self.settles("D59", [self.second_week("order", "earn", *rows), int(self.answer("pays:purpose:haul")["low"])], ["costs", -cr(10)])

    def test_607_a_goal_over_two_weeks(self):
        self.says(607, "200 + 100 = 300, so it `serves`")
        rows = [result("haul", 2 * DAY, "plates", 200), {**result("haul", 9 * DAY, "plates", 100), "id": "later"}, spend("f", 9 * DAY, "fuel", 20, purpose="haul")]
        self.assertEqual([self.second_week(level, "move", *rows, plates=300) for level in ("order", "standing")], ["serves", "costs"])

    def test_607_an_initiative_has_no_end(self):
        self.says(607, "An initiative or a standing service is judged for the period alone, against the goal of that period, and is never `unfinished`")
        rows = [spend("f", 9 * DAY, "fuel", 20, purpose="haul"), result("haul", 9 * DAY, "plates", 100)]
        self.assertEqual([self.second_week(level, "move", *rows, plates=300) for level in ("order", "standing")], ["unfinished", "costs"])
        self.settles("D60", self.second_week("initiative", "move", *rows, plates=300), "costs")

    def test_607_goods_set_aside_count_as_held(self):
        self.says(607, "jobs, trips, shipments, assets under construction and goods set aside for it")
        aside = lambda stock: begin("o", 3 * HOUR, "reserve", "aside-1", "aurora", stock, purpose="water-order")
        self.settles("D08", [self.order(left, aside) for left in (40, 20)], ["unfinished", "costs"])

    def shop(self, party, *bids):
        self.close(begins(1000), buy("b", HOUR, "water", 4, 40), sell("s", DAY, "water", 4, 60, party=party, purpose="guest-water"), count("c", 7 * DAY, 1000 - 40 + 60),
                   purposes=[purpose("guest-water", "standing", "earn")], quotes=[quote("water", "bid", bid, 4, DAY) for bid in bids])
        return self.verdict("guest-water")

    def test_607_a_friends_price(self):
        self.says(607, "at Vega's price it is 35 − 40 = −5 cr. The verdict is `unknown`. If Vega had bid 45 cr, 45 − 40 = +5 cr would still pay.")
        self.assertEqual([self.shop("pilot-5", "8.75"), self.shop("pilot-5", "11.25"), self.shop("vega")], ["unknown", "pays", "pays"])

    def test_607_a_friends_price_beside_no_other(self):
        self.says(607, "The independent bid | The sale brings nothing |")
        got = self.shop("pilot-5")
        self.shop("pilot-5", "8.75")
        self.assertEqual(got, "unknown")
        self.settles("D10", self.answer("pays:purpose:guest-water")["firm"], False)

    def test_607_an_unknown_buyer_is_at_worst_a_friend(self):
        self.says(607, "A sale to a related or unknown party above the independent price")
        self.says(805, "| Unknown party | It is a friend. The third answer of [602] leaves the deal out, and [504] (5) and [607] (10) test what it paid.")
        self.assertEqual([self.shop("stranger-1", "8.75"), self.shop("stranger-1", "11.25"), self.shop("stranger-1")], ["unknown", "pays", "unknown"])
        self.settles("D23", [self.answer("earned")["low"], self.answer("without-friends")["low"]], [str(cr(20)), "0"])

    def favor(self, party, *asks, far=(), given=False):
        came = event("b", "gain", HOUR, {"how": "contributed", "goods": [goods("water", 10, 10)]}, place="aurora", party=party) if given else buy("b", HOUR, "water", 10, 10, party=party)
        self.close(begins(1000), came, sell("s", DAY, "water", 10, 50, purpose="guest-water"), count("c", 7 * DAY, 1000 - 10 * (not given) + 50),
                   purposes=[purpose("guest-water", "standing", "earn")], quotes=[quote("water", "ask", ask, 10, HOUR) for ask in asks] + [quote("water", "ask", ask, 10, HOUR, "quarry") for ask in far])
        return self.verdict("guest-water")

    def test_607_a_favor_of_a_friend(self):
        self.says(607, "at Vega's price it is 50 − 10 × 6 = −10 cr. The verdict is `unknown`. With an ask of 4 cr, 50 − 10 × 4 = +10 cr would still pay.", "The independent ask when they came | The cost has no limit |",
                  "It is the same if the friend gives the water, with a receipt for 10 cr.")
        self.says(805, "A low price that it asked opens no answer")
        self.assertEqual([self.favor("pilot-5", 6), self.favor("pilot-5", 4), self.favor("pilot-5")], ["unknown", "pays", "unknown"])
        self.assertEqual([self.favor("stranger-1", 6), self.favor("kestrel", 6)], ["pays", "pays"])
        found = []
        for given in (False, True):
            verdict = self.favor("pilot-5", 6, given=given)
            found.append([verdict, self.answer("pays:purpose:guest-water")["low"], self.net("withoutFriends")])
        self.settles("D44", found, [["unknown", str(-cr(10)), -cr(10)]] * 2)

    def test_607_a_favor_beside_a_cheaper_place(self):
        self.says(403, "For a purchase, the asks at its place first, and those of other places for the units that are left", "The friend gave 10 × 6 − 10 = 50 cr.")
        self.assertEqual(self.favor("pilot-5", far=[2]), "pays")
        self.settles("D52", [self.favor("pilot-5", 6, far=[2]), self.answer("pays:purpose:guest-water")["low"], self.net("withoutFriends")], ["unknown", str(-cr(10)), -cr(10)])

    def one_partner(self, party):
        self.close(begins(1000), buy("b", DAY, "plate", 10, 80, party=party, purpose="shop"), sell("s", 3 * DAY, "plate", 10, 120, party=party, purpose="shop"), spend("u", 4 * DAY, "upkeep", 5, purpose="shop"),
                   count("c", 7 * DAY, 1035), shelf(plate=0), purposes=[purpose("shop", "standing", "earn")])
        self.assertEqual((self.net(), self.earned("sales")), (cr(35), 0))
        return self.both_ways("shop")

    def test_607_one_partner_for_both_deals(self):
        self.says(607, "So does what somebody outside paid for a ship, a facility or a right, and a gain on something that went to and fro ([317] (6)).",
                  "With 5 cr of upkeep the shop has 40 − 5 = +35 cr. The gain came from outside and counts as a sale, so the shop `pays`.")
        found = [self.one_partner("vega")]
        for came in (event("b", "begin", DAY, {"as": "right", "cash": [{"place": "treasury", "amount": str(cr(80))}]}, lot="berth-1", party="kestrel", purpose="shop", place="aurora"),
                     event("b", "buy", DAY, {"plant": [{"lot": "berth-1", "item": "workshop", "amount": str(cr(80))}], "by": [CASH]}, party="kestrel", purpose="shop", place="aurora")):
            self.close(begins(1000), came, event("s", "sell", 2 * DAY, {"plant": [{"lot": "berth-1", "amount": str(cr(120))}], "by": [CASH]}, party="vega", purpose="shop", place="aurora"),
                       count("c", 7 * DAY, 1040), purposes=[purpose("shop", "standing", "earn")])
            found.append(self.both_ways("shop"))
        self.assertEqual(found.pop(), ("pays", [40, 40], [40, 40]))
        self.settles("E48", found, [("pays", [35, 35], [35, 35]), ("pays", [40, 40], [40, 40])])

    def test_607_a_friend_takes_it_back(self):
        self.says(607, "If Vega were a friend, at worst nothing was gained: 0 − 5 = −5 cr, and the verdict would be `unknown`.")
        found, prices = [self.one_partner("pilot-5")], [quote("plate", side, price, 500, day * DAY) for side, price in (("bid", 9), ("ask", 10)) for day in (1, 2, 3, 7)]
        friend, sold = {"party": "pilot-5", "purpose": "shop"}, sell("c", 3 * DAY, "plate", 10, 90, purpose="shop")
        for stock, *week in ((0, buy("a", DAY, "plate", 20, 80, **friend), sell("b", 2 * DAY, "plate", 10, 60, **friend), sold), (10, buy("a", DAY, "plate", 10, 40, **friend), sell("b", 2 * DAY, "plate", 20, 300, **friend))):
            self.close(begins(1000, *[goods("plate", stock, 80, place="aurora")] * (stock > 0)), *week, shelf(plate=0), purposes=[purpose("shop", "standing", "earn")], quotes=prices)
            found.append(self.both_ways("shop"))
        self.settles("E49", found, [("unknown", [-5, 35], [-5, 35]), ("unknown", [90 - 100, 60 - 40 + 90 - 40], [-10, 70]), ("pays", [90 - 80, 300 - 40 - 80], [10, 180])])

    def test_607_a_friend_s_round_trip(self):
        self.says(607, '−20 + 40 = +20 cr is "at most", because the friend set both prices.', "With the same price both times nothing is gained, and the shop stands at −20 cr. The verdict is `unknown`.",
                  "| A gain on goods that went to and fro with a related or unknown party ([317] (6)) | The price of the first of the two deals | There is no gain |")
        water = [buy("w", HOUR, "water", 10, 30, party="kestrel", purpose="shop"), sell("v", 2 * HOUR, "water", 10, 10, purpose="shop")]
        found = {}
        for party, back in (("kestrel", 60), ("pilot-5", 100), ("pilot-5", 60), ("stranger-1", 60)):
            self.close(begins(1000, goods("crate", 10, 80, place="aurora")), *water, sell("s", DAY, "crate", 10, 100, party=party, purpose="shop"), buy("b", 3 * DAY, "crate", 10, back, party=party, purpose="shop"),
                       count("c", 7 * DAY, 980 + 100 - back), shelf(crate=10, water=0), purposes=[purpose("shop", "standing", "earn")])
            self.assertEqual(self.net(), cr(10 - 30 + 100 - back))
            found[party, back] = self.both_ways("shop")
        self.assertEqual([found.pop(("kestrel", 60)), found.pop(("pilot-5", 100))], [("pays", [20, 20], [20, 20]), ("costs", [-20, -20], [-20, -20])])
        self.settles("E21", [*found.values()], [("unknown", [-20, 20], [-20, 20])] * 2)

    def ten_water(self, came, *rows, cashed, ask, left=0, guests=20):
        self.close(begins(1000), *([earn("g", 4 * DAY, guests, party="kestrel", purpose="shop")] if guests else []), came, *rows, count("c", 7 * DAY, 1000 + guests + cashed),
                   *([] if left is None else [shelf(water=left)]), purposes=[purpose("shop", "standing", "earn")], quotes=[quote("water", "ask", ask, 50, day * DAY) for day in (1, 7) if ask])
        return self.both_ways("shop")

    def test_607_a_friend_s_goods_are_gone(self):
        self.says(607, "| Goods that a related party sold or brought in below the independent price, whether sold, used or lost | The independent ask when they came | The cost has no limit |")
        cheap, sale = buy("f", DAY, "water", 10, 10, party="pilot-5", purpose="shop"), sell("s", 3 * DAY, "water", 10, 50)
        waste = use("u", 3 * DAY, "water", 10, "waste")
        self.assertEqual(self.ten_water(cheap, use("u", 3 * DAY, "water", 10, "supplies", purpose="shop"), cashed=-10, ask=10), ("unknown", [-80, 10], [-80, 10]))
        self.assertEqual(self.ten_water(cheap, sale, cashed=40, ask=10), ("unknown", [-30, 60], [-30, 60]))
        want, found, third = [[-80, 10], [-80, 20], [None, 20], [None, 60]], [], []
        for rows, cashed, ask in (((waste,), -10, 10), ((), -10, 10), ((), -10, 0), ((sale,), 40, 0)):
            found.append(self.ten_water(cheap, *rows, cashed=cashed, ask=ask))
            third.append(self.both_ends("without-friends"))
        self.assertEqual([flow for _, flow, _ in found], want)
        self.assertEqual([third[0], third[3]], [[-80, -80], [None, 60]])
        self.settles("E24", [*(close for _, _, close in found), self.ten_water(cheap, cashed=-10, ask=10, left=None)[2], third[1]], [*want, [-80, 20], [-80, 20]])

    def test_805_an_open_sale_of_goods_without_a_price(self):
        cheap, sale = buy("f", DAY, "water", 10, 10, party="pilot-5", purpose="shop"), sell("s", 3 * DAY, "water", 10, 50, purpose="shop")
        mined, undated = event("f", "gain", DAY, {"how": "mined", "goods": [goods("water", 10, None)]}, place="aurora", purpose="shop"), {**sale, "effectiveMs": None}
        back = {**buy("b", 5 * DAY, "water", 10, 55, purpose="shop"), "evidence": []}
        found = [self.ten_water(mined, undated, cashed=0, ask=10, left=10), self.ten_water(cheap, undated, cashed=-10, ask=10, left=10), self.ten_water(cheap, sale, back, cashed=-15, ask=10, left=10)]
        self.settles("E25", found, [("unknown", [-30, high], [-30, high]) for high in (70, 60, 60)])

    def test_602_from_friend_to_friend(self):
        self.says(602, "Without both deals there was no water, and the third answer is 0. If Vega buys them for 50 cr, the third answer counts the 60 cr that others ask: 50 − 60 = −10 cr.")
        cheap, mined = buy("f", DAY, "water", 10, 10, party="pilot-5"), event("f", "gain", DAY, {"how": "mined", "goods": [goods("water", 10, None)]}, place="aurora")
        found = {}
        for name, came, party, price in (("friend", cheap, "pilot-5", 80), ("vega", cheap, "vega", 50), ("stranger", cheap, "stranger-1", 80), ("mined", mined, "pilot-5", 80)):
            self.close(begins(1000), came, sell("s", 3 * DAY, "water", 10, price, party=party), count("c", 7 * DAY, 1000 + price - (10 if came is cheap else 0)), shelf(water=0),
                       quotes=[quote("water", side, each, 50, day * DAY) for side, each in (("ask", 6), ("bid", 4)) for day in (1, 3, 7)])
            found[name] = self.both_ends("without-friends")
        self.assertEqual([found["friend"], found["vega"]], [[0, 0], [-10, -10]])
        self.settles("E27", [found["stranger"], found["mined"]], [[0, 20], [-20, 0]])

    def test_805_brought_in_and_not_counted(self):
        self.says(805, "A thing can be lost only once: together its open items take at most its carrying amount. What the group may owe for it comes on top.")
        brings = event("f", "gain", 6 * DAY, {"how": "contributed", "goods": [goods("water", 10, 10)]}, place="aurora", party="pilot-5")
        found = []
        for told in ([shelf(water=10)], [shelf(water=0)], []):
            self.close(begins(1000), brings, count("c", 7 * DAY, 1000), *told)
            found.append(self.both_ends("solvent"))
        self.assertEqual(found[:2], [[1000, 1010], [990, 1010]])
        self.settles("E28", found[2], [990, 1010])

    def test_805_a_cheap_ship_for_one_day(self):
        self.says(805, "At worst the friend still wants the rest of the price, 500 − 10 = 490 cr, and 270 − 490 = −220 cr.")
        owing = event("start", "open", 0, {"balances": [cash(100), line("borrowed", 300, lot="loan-1", party="vega")]})
        bought = event("b", "buy", 7 * DAY - 2 * HOUR, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": str(cr(10))}], "by": [CASH]}, place="aurora", party="pilot-5")
        resold = event("s", "sell", 7 * DAY - HOUR, {"plant": [{"lot": "ship-1", "amount": str(cr(480))}], "by": [CASH]}, place="aurora", party="vega")
        self.close(owing, bought, resold, count("c", 7 * DAY, 570), quotes=[quote("hauler", "ask", 500, 1, 7 * DAY)])
        found = [self.both_ends(name) for name in ("solvent", "pays-debts")]
        water = buy("f", 6 * DAY, "water", 10, 10, party="pilot-5")
        asks = [quote("water", "ask", 6, 50, 6 * DAY)]
        self.close(begins(1000), water, count("c", 7 * DAY, 990), shelf(water=10), quotes=[*asks, quote("water", "bid", 4, 50, 7 * DAY)])
        self.assertEqual(self.both_ends("solvent"), [1000, 1000])
        self.close(begins(1000), water, sell("s", 6 * DAY + HOUR, "water", 10, 50), count("c", 7 * DAY, 1040), shelf(water=0), quotes=asks)
        self.settles("E29", [*found, self.both_ends("solvent")], [[-220, 270], [-220, 270], [990, 1040]])

    def test_805_a_loan_to_a_friend(self):
        self.says(805, "At worst the friend never pays, so the loan was a gift: 20 − 80 = −60 cr.", "A report that begins after the loan tests it by [318], like any claim.")
        lent = event("l", "pay", 5 * DAY, {"from": [CASH], "to": [line("lent", 80, lot="claim-1")]}, party="pilot-5", purpose="shop")
        guests = [earn(f"g{day}", day * DAY, 20, party="kestrel", purpose="shop") for day in (4, 10)]
        found = []
        for start, stop in ((0, 7), (7, 11)):
            self.close(begins(1000), lent, *guests, count("c", 7 * DAY, 940), count("d", 11 * DAY, 960), purposes=[purpose("shop", "standing", "earn")],
                       period={"fromMs": str(start * DAY), "toMs": str(stop * DAY), "knownByMs": str((stop + 1) * DAY)})
            self.assertEqual([self.net(), self.both_ends("without-friends")], [cr(20), [20, 20]])
            found.append([*self.both_ways("shop")[1:], self.both_ends("earned")])
        self.assertEqual([flows for flows, *_ in found], [[-60, 20], [20, 20]])
        self.settles("E30", found, [[[-60, 20]] * 3, [[20, 20]] * 3])

    def test_805_a_payment_that_nobody_can_show(self):
        self.says(805, "The deals, gifts and support that it undoes or that undo it ([317] (6), [312] (4))", "The claims and debts that it pays | They are open again")
        sale = event("s", "sell", 2 * DAY, {"goods": [goods("plate", 10, 80)], "by": [line("receivable", 80, lot="claim-1")]}, party="pilot-5", place="aurora", purpose="shop")
        came = event("r", "collect", 4 * DAY, {"from": [{"as": "receivable", "lot": "claim-1"}], "to": [cash(80)]}, party="pilot-5", purpose="shop")
        owing = event("start", "open", 0, {"balances": [cash(1000), line("borrowed", 300, lot="loan-1", party="vega")]})
        repaid = event("r", "pay", 4 * DAY, {"from": [CASH], "to": [line("borrowed", 100, lot="loan-1")]}, party="vega")
        found = []
        for records in (["receipt-r"], []):
            self.close(begins(1000, goods("plate", 10, 30, place="aurora")), sale, {**came, "evidence": records}, count("c", 7 * DAY, 1080), shelf(plate=0),
                       purposes=[purpose("shop", "standing", "earn")], quotes=[quote("plate", "bid", 4, 50, day * DAY) for day in (2, 7)])
            shop = [*self.both_ways("shop")[1:], self.both_ends("earned"), self.both_ends("solvent")]
            self.close(owing, {**repaid, "evidence": records}, count("c", 7 * DAY, 900))
            found.append([*shop, self.both_ends("solvent")])
        self.assertEqual(found[0], [[10, 50], [10, 50], [50, 50], [1040, 1080], [700, 700]])
        self.assertEqual(found[1][0], [-30, 50])
        self.settles("E31", found[1], [[-30, 50], [-30, 50], [-30, 50 + 80], [1000, 1080 + 80], [600, 700]])

    def test_805_the_only_purchase(self):
        self.says(805, "Others ask 6 cr each, so at worst it is 50 − 10 × 6 = −10 cr.", "If the pool then holds too little, the rest came in without a price ([203] (7))")
        typed = {**buy("b", DAY, "water", 10, 1, party="kestrel", purpose="shop"), "evidence": []}
        dear, waste = buy("b", DAY, "water", 10, 30, party="kestrel", purpose="shop"), use("u", 3 * DAY, "water", 10, "waste")
        found = [self.ten_water(typed, sell("s", 3 * DAY, "water", 10, 50, purpose="shop"), cashed=49, ask=6, guests=0),
                 self.ten_water({**dear, "effectiveMs": None}, waste, cashed=-30, ask=6), self.ten_water({**dear, "evidence": []}, waste, cashed=-30, ask=6)]
        job = begin("j", int(2.5 * DAY), "job", "job-1", "aurora", goods("water", 10), purpose="shop")
        made = event("y", "yield", 3 * DAY, {"used": [goods("water", 10)], "goods": [goods("plate", 10)], "final": True, "to": {"place": "aurora"}}, lot="job-1", purpose="shop")
        for records in (["receipt-y"], []):
            self.close(begins(1000), earn("g", 4 * DAY, 20, party="kestrel", purpose="shop"), dear, job, {**made, "evidence": records}, sell("s", 5 * DAY, "plate", 10, 50, purpose="shop"),
                       count("c", 7 * DAY, 1040), shelf(water=0, plate=0), purposes=[purpose("shop", "standing", "earn")], quotes=[quote("plate", "ask", 9, 50, 7 * DAY)])
            ends = self.both_ways("shop")
            self.assertTrue(ends == ("pays", [40, 40], [40, 40]) if records else ends[0] == "unknown" and max(ends[1][0], ends[2][0]) <= 20 + 50 - 90, ends)
        self.close(begins(1000), earn("g", 4 * DAY, 20, party="kestrel", purpose="shop"), {**dear, "effectiveMs": None}, shelf(water=0), purposes=[purpose("shop", "standing", "earn")])
        found.append(self.both_ways("shop"))
        hull = lambda amount: [{"lot": "ship-1", "item": "hauler", "amount": str(cr(amount))}]
        bought = {**event("b", "buy", DAY, {"plant": hull(80), "by": [CASH]}, place="aurora", party="kestrel", purpose="shop"), "evidence": []}
        sold = event("s", "sell", 3 * DAY, {"plant": hull(100), "by": [CASH]}, place="aurora", party="vega", purpose="shop")
        self.close(begins(1000), earn("g", 4 * DAY, 20, party="kestrel", purpose="shop"), bought, sold, purposes=[purpose("shop", "standing", "earn")], quotes=[quote("hauler", "ask", 90, 5, day * DAY) for day in (3, 7)])
        found.append(self.both_ways("shop"))
        self.settles("E26", found, [("unknown", [-10, 50], [-10, 50]), ("unknown", [-10, 20], [-10, 20]), ("unknown", [-10, 20], [-10, 20]),
                                    ("unknown", [20 - 30, 20], [20 - 30, 20]), ("pays", [20 + 100 - 90, 20 + 100], [20 + 100 - 90, 20 + 100])])

    def judged(self, *rows, cashed, names=("order-1",), kind="order"):
        self.close(begins(1000), *rows, count("c", 7 * DAY, 1000 + cashed), purposes=[purpose("watch", "standing", "defend", days=7), *(purpose(name, kind, "earn") for name in names)])
        return [self.both_ways(name) for name in names]

    def test_607_a_loss_belongs_to_what_it_came_from(self):
        self.says(607, "With them it is 50 − 40 − 60 = −50 cr, and the verdict is `costs`.")
        self.says(805, "What an open item loses at its worst belongs to the purpose that the thing came from, like any other loss ([607] (5)).")
        crates = lambda name, time, amount, order="order-1": buy(name, time, "crate", 10, amount, purpose=order)
        off = lambda amount, **at: event("w", "impair", 2 * DAY, {"cause": "price", "goods": [goods("crate", 10, amount)]}, place="aurora", **at)
        found = [self.judged(crates("b", DAY, 100), off(60), sell("s", 3 * DAY, "crate", 10, 50, purpose="order-1"), cashed=-50)]
        claim = {"goods": [goods("crate", 10, 150)], "by": [line("receivable", 150, lot="claim-1")]}
        found.append(self.judged(crates("b", DAY, 100), event("s", "sell", 2 * DAY, claim, place="aurora", party="vega", purpose="order-1"),
                                 event("w", "impair", 3 * DAY, {"cause": "credit", "claims": [{"as": "receivable", "lot": "claim-1", "amount": str(cr(150))}]}, party="vega"), cashed=-100))
        raid = event("x", "lose", 2 * DAY, {"cause": "raid", "goods": [goods("crate", 5)]}, place="aurora")
        rest = sell("s", 3 * DAY, "crate", 5, 60, purpose="order-1")
        found.append(self.judged(crates("b", DAY, 100), raid, rest, cashed=-40))
        found.append(self.judged(crates("b", DAY, 100), event("shelf", "count", 2 * DAY, {"goods": [{"item": "crate", "units": "5"}]}, place="aurora"), rest, cashed=-40))
        both = [sell(f"s{order}", 3 * DAY, "crate", 10, 80, purpose=f"order-{order}") for order in (1, 2)]
        half = event("w", "impair", 2 * DAY, {"cause": "price", "goods": [goods("crate", 20, 40)]}, place="aurora")
        found.append(self.judged(crates("b1", DAY, 100), crates("b2", DAY, 60, "order-2"), half, *both, cashed=0, names=("order-1", "order-2")))
        self.says(607, "The +10 cr of the order are \"at most\", and its verdict is `unknown`.")
        found.append(self.judged(crates("b", DAY, 100), off(60, purpose="watch"), sell("s", 3 * DAY, "crate", 10, 50, purpose="order-1"), cashed=-50))
        want = [[("costs", [-50, -50])], [("costs", [-100, -100])], [("costs", [-40, -40])], [("unknown", [-40, 10])], [("costs", [-5, -5]), ("pays", [5, 5])], [("unknown", [-50, 10])]]
        self.assertEqual([[row[:2] for row in rows] for rows in found], want)
        self.settles("D94", [[row[2] for row in rows] for rows in found], [[ends for _, ends in rows] for rows in want])

    def test_607_a_forgotten_purpose(self):
        self.says(607, "At worst the fuel was for the shop, and it is 60 − 40 − 25 = −5 cr. The verdict is `unknown` ([805]). Fuel of a pilot who did nothing for the shop leaves it at `pays`, unless the shop had bought that fuel.")
        self.says(607, "If the entry leaves the pilot out too, the ship that the fuel came from says who it was ([108]).")
        found = []
        places = [place("treasury"), place("aurora"), place("pilot-1"), place("ship-1", "pilot-1"), place("pilot-2"), place("ship-2", "pilot-2")]
        for tag, tank, buyer in (({"actor": "pilot-1", "purpose": "shop"}, "aurora", None), ({"actor": "pilot-2"}, "aurora", None), ({}, "ship-2", None),
                                 ({"actor": "pilot-1"}, "aurora", None), ({"actor": "pilot-2"}, "aurora", "shop"), ({}, "ship-1", None)):
            stock = [goods("water", 4, 40, place="aurora")] + [goods("fuel", 25, 25, place=tank)] * (not buyer)
            bought = [buy("b", HOUR, "fuel", 25, 25, purpose=buyer, actor="pilot-2")] * bool(buyer)
            burned = event("f", "use", 2 * DAY, {"goods": [goods("fuel", 25)], "from": {"place": tank}, "into": [{"as": "fuel"}]}, place="aurora", **tag)
            self.close(begins(1000, *stock), *bought, sell("s", DAY, "water", 4, 60, purpose="shop", actor="pilot-1"), burned, count("c", 7 * DAY, 1060 - 25 * bool(buyer)),
                       purposes=[purpose("shop", "standing", "earn")], places=places)
            found.append(self.both_ways("shop"))
        self.assertEqual(found[:3], [("costs", [-5, -5], [-5, -5]), ("pays", [20, 20], [20, 20]), ("pays", [20, 20], [20, 20])])
        self.assertEqual([row[:2] for row in found[3:]], [("unknown", [-5, 20])] * 3)
        self.settles("D95", [row[2] for row in found[3:]], [[-5, 20]] * 3)

    def test_607_a_patron(self):
        self.says(607, "Without the patron it is 30 − 40 = −10 cr, so it stands among the leaks as one that looks good. An insurance payment for something that the shop never lost would look the same.")
        leaks = []
        for word, price in (("support", 30), ("grant", 30), ("recovery", 30), ("support", 45)):
            helped = event("g", "collect", 2 * DAY, {"from": [{"as": word}], "to": [cash(15)]}, party="reserve", purpose="shop")
            self.close(begins(1000, goods("water", 4, 40, place="aurora")), sell("s", DAY, "water", 4, price, purpose="shop"), helped, count("c", 7 * DAY, 1015 + price), purposes=[purpose("shop", "standing", "earn")])
            self.assertEqual([self.verdict("shop"), self.answer("pays:purpose:shop")["value"]], ["pays", str(cr(price + 15 - 40))])
            leaks.append(len([row for row in self.flows["findings"] if row["purpose"] == "shop"]))
        self.settles("D96", leaks, [1, 1, 1, 0])

    def test_607_ore_that_others_want(self):
        self.says(607, "so the refinery stands among the leaks as one that looks good. If Kestrel sells such plates for 180 cr each, they were dear to make as well: 800 + 80 − 4 × 180 = 160 cr. With a bid of 12 cr nothing leaks: 600 − 40 × 12 − 80 = +40 cr.")
        melted = event("m", "yield", 2 * DAY + HOUR, {"used": [goods("ore", 40)], "goods": [goods("plate", 4)], "final": True, "to": {"place": "foundry"}}, lot="job-1", purpose="refinery")
        rows = [begins(1000, goods("ore", 40, 320, place="foundry")), begin("j", 2 * DAY, "job", "job-1", "foundry", goods("ore", 40), purpose="refinery"),
                event("f", "spend", 2 * DAY, {"by": [CASH], "into": [{"to": "job-1", "as": "fee", "amount": str(cr(80))}]}, purpose="refinery"), melted,
                sell("s", 3 * DAY, "plate", 4, 600, place="foundry", party="kestrel", purpose="refinery")]
        leaks = []
        for bid, *asks in ((20,), (12,), (20, 180), (12, 180)):
            quotes = [quote("ore", "bid", bid, 40, 2 * DAY, "foundry"), *(quote("plate", "ask", ask, 4, 2 * DAY, "foundry") for ask in asks)]
            self.close(*rows, purposes=[purpose("refinery", "standing", "earn")], quotes=quotes)
            self.assertEqual(self.both_ways("refinery"), ("pays", [200, 200], [200, 200]))
            leaks.append([len([row for row in self.flows["findings"] if row["purpose"] == "refinery" and not row["kind"].startswith("dear")]),
                          [row["amount"] for row in self.flows["findings"] if row["kind"].startswith("dear")]])
        self.settles("E37", leaks, [[1, []], [0, []], [1, [str(cr(160))]], [0, []]])

    def test_607_does_the_watch_help(self):
        self.says(607, "| Hours on watch | 0 | 12 |", "| Used, cr | 0 | 20 |", "| Lost to raiders at Quarry, cr | 64 | 9 |")
        watch = hours("h", 10 * DAY, purpose="quarry-watch", work=12)
        rows = [begins(1000, goods("ore", 100, 100, place="quarry"), goods("ore", 50, 50, place="aurora"), goods("fuel", 20, 20, place="quarry")), use("r1", 2 * DAY, "ore", 40, "loss", place="quarry"),
                use("r2", 5 * DAY, "ore", 24, "loss", place="quarry"), use("r3", 6 * DAY, "ore", 30, "loss"), use("f", 8 * DAY, "fuel", 20, "fuel", place="quarry", purpose="quarry-watch"),
                use("r4", 9 * DAY, "ore", 9, "loss", place="quarry"), {**watch, "at": {**watch["at"], "place": "quarry"}}, result("quarry-watch", 10 * DAY, "days", 3)]
        found = []
        for first in (0, 7):
            self.close(*rows, purposes=[purpose("quarry-watch", "standing", "defend", days=7)], period={"fromMs": str(first * DAY), "toMs": str((first + 7) * DAY), "knownByMs": str((first + 8) * DAY)})
            quarry = next(row for cut in self.flows["cuts"] if cut["by"] == "place" for row in cut["rows"] if row["id"] == "quarry")
            found.append([int(quarry["workMs"]) // HOUR, int(quarry["used"]) // 100, int(quarry["lost"]) // 100])
        self.assertEqual([found, self.verdict("quarry-watch")], [[[0, 0, 40 + 24], [12, 20, 9]], "costs"])

    def test_607_a_share_of_the_rent(self):
        self.says(607, "Beside what it used stands its share of costs that one entry divides between it and others, such as rent ([305] (3), [1004] (3)). When the work stops, that share stays, unless the common cost falls with it.")
        works = [purpose("shop", "standing", "earn"), purpose("station", "standing", "support", days=1)]
        shares = [{**line("upkeep", 25), "purpose": "shop"}, {**line("upkeep", 75), "purpose": "station"}]
        bill = lambda name, *into: event(name, "spend", 2 * DAY, {"by": [CASH], "into": list(into)}, party="yard", place="aurora")
        share = lambda name: int(next(row for row in self.flows["purposes"] if row["id"] == name)["shared"]["amount"])
        said = []
        for bills in ([bill("rent", *shares)], [bill("rent-1", shares[0]), bill("rent-2", shares[1])]):
            self.close(begins(1000, goods("water", 4, 45, place="aurora")), sell("s", DAY, "water", 4, 60, purpose="shop"), *bills, purposes=works)
            self.assertEqual(self.both_ways("shop"), ("costs", [-10, -10], [-10, -10]))
            said.append(share("shop"))
        self.close(begins(1000), event("r", "begin", HOUR, {"as": "run"}, lot="run-1", place="quarry", purpose="mine"), {**bill("rent", {**line("upkeep", 25), "to": "run-1"}, shares[1]), "effectiveMs": str(2 * HOUR)},
                   lands("y", 3 * HOUR, "run-1", "aurora", goods("ore", 25), purpose="mine"), sell("s", DAY, "ore", 10, 80, purpose="shop"), purposes=[*works, purpose("mine", "standing", "make")])
        said += [share("shop"), share("station")]
        self.settles("E38", said, [cr(25), 0, cr(25 * 10 // 25), cr(75)])

    def mine(self, *waste):
        rows = [begins(1000), buy("b", HOUR, "fuel", 9, 90), event("r", "begin", 2 * HOUR, {"as": "run"}, lot="run-1", place="quarry", purpose="mining"),
                fuel("f", 3 * HOUR, 5, "run-1", purpose="mining"), *waste, lands("y", 4 * HOUR, "run-1", "aurora", goods("ore", 25), purpose="mining"),
                sell("s", DAY, "ore", 25, 80, purpose="ore-sales")]
        self.close(*rows, purposes=[purpose("mining", "standing", "make"), purpose("ore-sales", "standing", "earn")])
        return [self.verdict("mining"), self.verdict("ore-sales")]

    def test_607_a_goal_of_zero(self):
        self.says(607, "needs a goal above zero, set before the work")
        self.close(begins(1000), spend("s", DAY, "upkeep", 20, purpose="watch"), purposes=[purpose("watch", "standing", "defend", days=0)])
        self.settles("D46", self.verdict("watch"), "unknown")

    def test_607_a_mine_feeds_a_shop(self):
        self.says(607, "its verdict is `feeds`: judge the purposes it fed")
        self.assertEqual(self.mine(), ["feeds", "pays"])

    def test_607_a_mine_that_wastes_does_not_only_feed(self):
        self.says(607, "all its cost went on with its goods")
        self.settles("D09", self.mine(use("w", 3 * HOUR, "fuel", 4, "waste", purpose="mining")), ["unknown", "pays"])

    def test_607_work_without_a_goal(self):
        self.says(607, "Without one, print the results and answer `unknown`")
        self.close(begins(1000), buy("b", HOUR, "ore", 10, 40, place="foundry"), begin("j", DAY, "job", "job-1", "foundry", goods("ore", 10), purpose="spare-parts"), inside("job-1", "ore", 10), purposes=[purpose("spare-parts", "order", "make")])
        self.settles("D07", self.verdict("spare-parts"), "unknown")

    def test_607_dear_to_fetch(self):
        self.says(607, "| Dear to make or fetch | Goods that were made at a place, or brought there, cost more than the lowest independent ask at that place ([403]) |")
        landed = {"how": "landed", "goods": [goods("crate", 10)], "to": {"place": "borealis"}, "final": True}
        rows = [begins(1000, goods("fuel", 20, 20, place="aurora")), buy("b", HOUR, "crate", 10, 30), begin("go", DAY, "run", "haul-1", "aurora", goods("crate", 10)),
                fuel("burn", DAY, 20, "haul-1"), event("land", "yield", DAY + HOUR, landed, lot="haul-1")]
        self.close(*rows, quotes=[quote("crate", "ask", 4, 10, DAY, "borealis")])
        self.assertEqual([self.pile("crate", "borealis")[key] for key in ("closing", "cost")], ["10", str(cr(30 + 20))])
        self.settles("D41", [row["amount"] for row in self.flows["findings"] if row["kind"].startswith("dear")], [str(cr(50 - 10 * 4))])

    def test_607_too_little_per_hour(self):
        self.says(607, "| Too little per hour | An `earn` purpose brought less than the policy asks for each of its hours, those behind its goods included (sentence 6) |")
        rows = [begins(1000), buy("b", HOUR, "crate", 10, 20), sell("s", DAY, "crate", 10, 30, purpose="shop"), hours("h", DAY, purpose="shop", work=5)]
        for least, short in ((3, [str(cr(5 * 3 - (30 - 20)))]), (2, [])):
            self.close(*rows, purposes=[purpose("shop", "standing", "earn")], limits={"perHour": str(cr(least))})
            self.assertEqual([row["amount"] for row in self.flows["findings"] if row["kind"] == "low-per-hour"], short)

    def test_607_ships_that_never_fly(self):
        self.says(607, "| Ships that never fly | No trip, job or hour of work names the ship or machine since the middle of the period, nor for half the limit of [318], and it stayed where it was.")
        ships = [event(name, "buy", HOUR, {"plant": [{"lot": name, "item": "hauler", "amount": str(cr(40))}], "by": [CASH]}, place="aurora", party="vega", purpose="haul") for name in ("ship-1", "ship-2")]
        trip = [event("go", "begin", 5 * DAY, {"as": "run", "with": "ship-1"}, lot="trip-1", place="aurora", purpose="haul"), event("back", "close", 6 * DAY, {}, lot="trip-1")]
        self.close(begins(1000), *ships, *trip, purposes=[purpose("haul", "standing", "move")])
        asked = [json.dumps(row) for row in self.flows["findings"]]
        self.settles("D49", [any(name in row for row in asked) for name in ("ship-1", "ship-2")], [False, True])

    def test_607_hours_in_goods(self):
        self.says(607, "Behind the sale stand (4 + 2) × 5 ÷ 10 + 1 = 4 hours, so an hour brings 40 ÷ 4 = 10 cr.")
        melted = {"used": [goods("ore", 30)], "goods": [goods("plate", 10)], "final": True, "to": {"place": "foundry"}}
        rows = [begins(1000, goods("fuel", 5, 20, place="aurora")), begin("out", HOUR, "run", "run-1", "quarry", purpose="mining"), fuel("burn", HOUR, 5, "run-1", purpose="mining"),
                lands("ore", 5 * HOUR, "run-1", "foundry", goods("ore", 30), purpose="mining"), hours("dig", 5 * HOUR, purpose="mining", work=4),
                begin("melt", 6 * HOUR, "job", "job-1", "foundry", goods("ore", 30), purpose="refining"), event("plates", "yield", 8 * HOUR, melted, lot="job-1", purpose="refining"),
                hours("watch", 8 * HOUR, purpose="refining", work=2), sell("sale", DAY, "plate", 5, 50, purpose="shop", place="foundry"), hours("talk", DAY, purpose="shop", work=1)]
        self.close(*rows, purposes=[purpose("mining", "standing", "make"), purpose("refining", "standing", "make"), purpose("shop", "standing", "earn")])
        [shop] = [row for row in self.flows["purposes"] if row["id"] == "shop"]
        self.assertEqual([shop["ownMs"], shop["fullMs"], shop["perHour"], shop["verdict"]], [str(HOUR), str(4 * HOUR), str(cr(10)), "pays"])

    def test_607_hours_without_a_sale(self):
        self.says(607, "One that used only hours is not.")
        self.close(begins(1000), hours("h", 5 * DAY, purpose="shop", work=40), purposes=[purpose("shop", "standing", "earn")])
        self.settles("D11", [self.verdict("shop"), len(self.flows["findings"])], ["costs", 1])

    def test_607_small_leaks_share_a_row(self):
        self.says(607, "Leaks below the limit of [805] may stand in one row, with their number and sum.")
        self.close(begins(1000), *(spend(f"g{day}", day * DAY, "upkeep", "0.80") for day in (1, 2, 3)), materiality=str(cr(3)))
        self.settles("D12", [(row["kind"], row["amount"], row["count"]) for row in self.flows["findings"]], [("no-purpose", str(cr("2.40")), "3")])

    def test_609_one_page_for_one_pilot(self):
        self.says(609, "| **Result:** 75 + 30 − 20 − 1 | 84 | |", "| **Closing:** 230 + 84 − 2 | 312 | |", "| Status | `closed`.")
        who = {"entity": "pilot-1", "party": "aurora-exchange"}
        rows = [begins(150, goods("fuel", 40, 80, place="tank"), entity="pilot-1"), event("trip", "begin", HOUR, {"as": "run"}, lot="run-1", place="quarry", entity="pilot-1"),
                event("burn", "use", HOUR, {"goods": [goods("fuel", 10)], "from": {"place": "tank"}, "into": [{"to": "run-1", "as": "fuel"}]}, entity="pilot-1"),
                event("cover", "begin", HOUR, {"as": "prepaid", "cash": [{"place": "treasury", "amount": str(cr(7))}], "life": {"in": "days", "units": "7"}}, lot="policy-1", **{**who, "party": "insurer"}),
                lands("ore", 3 * HOUR, "run-1", "aurora", goods("ore", 20), entity="pilot-1"), sell("s", 4 * HOUR, "ore", 15, 75, **who),
                sell("mission", 5 * HOUR, "ore", 5, 30, **who), buy("tank", 6 * HOUR, "fuel", 10, 25, **{**who, "place": "tank"}),
                event("day", "wear", DAY, {"units": "1", "into": [{"as": "premium"}]}, lot="policy-1", entity="pilot-1"),
                event("end", "count", DAY, {"cash": [{"place": "treasury", "amount": str(cr(221))}], "goods": [goods("fuel", 40, place="tank")]}, entity="pilot-1")]
        self.close(*rows, entity="pilot-1", days=1, materiality=str(cr("2.30")), parties=[{"id": "pilot-1", "kind": "self"}, {"id": "aurora-exchange", "kind": "autonomous"}, {"id": "insurer", "kind": "autonomous"}])
        self.assertEqual([self.change(name) for name in ("opening", "result", "unidentified", "closing")], [cr(230), cr(84), -cr(2), cr(312)])
        self.assertEqual([self.holds("cash"), self.holds("stock"), self.holds("advances"), self.statement["status"]], [cr(221), cr(85), cr(6), "closed"])

    def test_805_many_small_gaps(self):
        self.says(805, "Three gaps of 0.80 cr on one line are 3 × 0.80 = 2.40 cr. Each is small. Together they are material.")
        for gaps, status in ((2, "closed"), (3, "provisional")):
            found = [event(f"g{day}", "gap", day * DAY, {"how": "found", "cash": [{"place": "treasury", "amount": str(cr("0.80"))}]}) for day in range(1, gaps + 1)]
            self.close(begins(188), earn("s", DAY, 12), *found, event("c", "count", 7 * DAY, {"cash": [{"place": "treasury", "amount": str(cr(200) + gaps * cr("0.80"))}]}), materiality=str(cr(2)))
            self.assertEqual(self.statement["status"], status)

    def test_805_lost_only_once(self):
        self.says(805, "At worst the crates cost 100 cr, not 100 + 100 − 60 = 140 cr.")
        self.says(318, "This rule comes before [306]: what it writes off is not tested against bids any more.")
        away = begin("p", DAY, "parcel", "parcel-1", "aurora", goods("crate", 10), party="kestrel")
        self.close(begins(1000), buy("b", HOUR, "crate", 10, 100), away, count("c", 10 * DAY, 900), quotes=[quote("crate", "bid", 6, 10, 10 * DAY)], days=10)
        self.assertEqual([row["amount"] for row in self.notes("sits-still", unit="cr")], [str(cr(100))])
        low = [int(self.answer("earned")["low"])]
        self.says(805, "A thing can be lost only once: together its open items take at most its carrying amount.")
        self.close(begins(1000), buy("b", HOUR, "plate", 10, 80), count("c", 7 * DAY, 920), quotes=[quote("plate", "bid", 6, 6, 7 * DAY)])
        self.settles("D58", [*low, int(self.answer("earned")["low"])], [-cr(100), -cr(80)])

    def test_805_written_off_in_advance(self):
        self.says(805, "| Write-off above what its rule said at that moment, or a cost for what has not happened ([104] (7)) | It stays | It is taken back |")
        self.says(104, "It shows 20 − 8 = 12 cr.")
        plates = [buy("b", HOUR, "plate", 10, 80), event("w", "impair", DAY, {"cause": "price", "goods": [goods("plate", 10, 30)]}, place="aurora"),
                  event("shelf", "count", 7 * DAY, {"goods": [goods("plate", 10)]}, place="aurora"), count("c", 7 * DAY, 1000 + 20 - 80)]
        loan = [event("l", "pay", HOUR, {"from": [cash(100)], "to": [{"as": "lent", "dueMs": str(30 * DAY)}]}, lot="loan-1", party="vega"),
                event("w", "impair", DAY, {"cause": "credit", "claims": [{"as": "lent", "lot": "loan-1", "amount": str(cr(100))}]}, party="vega"), count("c", 7 * DAY, 1000 + 20 - 100)]
        raids = [event("w", "spend", DAY, {"by": [line("provision", 8, lot="raids")], "into": [line("loss", 8)]}), count("c", 7 * DAY, 1000 + 20)]
        found, value = [], []
        for rows in (plates, loan, raids):
            self.close(begins(1000), earn("s", HOUR, 20), *rows, quotes=[quote("plate", "bid", 9, 10, day * DAY) for day in (1, 7)])
            value.append(int(self.answer("earned")["value"]))
            found.append([int(self.answer("earned")[end]) for end in ("low", "high")])
        self.assertEqual(value, [cr(20 - 30), cr(20 - 100), cr(20 - 8)])
        self.settles("D86", found, [[low, cr(20)] for low in value])

    def test_805_back_on_the_eighth_day(self):
        self.says(805, "At worst the assets are 500 − 90 = 410 cr lower.")
        first = event("start", "open", 0, {"balances": [cash(1000), line("borrowed", 1300, lot="loan-1", party="vega")],
                                           "plant": [{"lot": "ship-1", "item": "hauler", "place": "aurora", "amount": str(cr(80))}]})
        gone = event("s", "sell", DAY, {"plant": [{"lot": "ship-1", "amount": str(cr(500))}], "by": [CASH]}, place="aurora", party="pilot-5")
        back = event("b", "buy", 9 * DAY, {"plant": [{"lot": "ship-2", "item": "hauler", "amount": str(cr(500))}], "by": [CASH]}, place="aurora", party="pilot-5")
        self.close(first, gone, back, count("c", 10 * DAY, 1000), fleet(10 * DAY, **{"2": "1"}), days=10, quotes=[quote("hauler", "ask", 90, 1, 9 * DAY)])
        self.assertEqual([self.holds("plant"), self.earned("disposal-gains")], [cr(500), cr(420)])
        said = self.answer("solvent")
        self.settles("D74", [int(said["low"]), said["firm"]], [cr(1000 + 500 - 1300 - 410), False])

    def test_805_dear_plates(self):
        self.says(805, "| Thing still held for use above the independent price ([403]). Credits that an independent party took for it are not in doubt | It is worth that price. Without one, the part of its cost that a related party took, at whatever step, is worth nothing, and so is what anybody brought in.")
        first = event("start", "open", 0, {"balances": [cash(1000), line("borrowed", 700, lot="loan-1", party="vega")]})
        rows = [first, buy("b", DAY, "plate", 20, 400, party="pilot-5"), use("u", 2 * DAY, "plate", 10, "supplies"),
                count("c", 7 * DAY, 600), event("shelf", "count", 7 * DAY, {"goods": [goods("plate", 10)]}, place="aurora")]
        asked, wanted = quote("plate", "ask", 8, 20, DAY), quote("plate", "bid", 6, 10, 7 * DAY)
        found = {}
        for word, quotes in (("supply", [asked]), ("sale", [asked, wanted]), ("sale", [asked])):
            self.close(*rows, quotes=quotes, uses=[{"item": "plate", "place": "aurora", "designation": word}])
            found[word, len(quotes)] = [int(self.answer("solvent")[end]) for end in ("low", "value")]
        value = 600 + 10 * 20 - 700
        self.assertEqual(found, {("supply", 1): [cr(value - 10 * (20 - 8)), cr(value)], ("sale", 2): [cr(value - 10 * (20 - 6)), cr(value)], ("sale", 1): [cr(value - 10 * 20), cr(value)]})

    def test_805_a_dear_thing_for_use(self):
        self.says(403, "A thing for use takes the one nearest to its arrival, and the one at the end only if there was none.")
        self.says(805, "and the assets and the result of the period are 500 − 90 = 410 cr lower. Without Vega's offer the hauler keeps its cost, at worst too.",
                  "A hauler that a friend brings in at 500 cr is worth 90 cr at worst as well, and nothing without the offer. The result stays, because the group gave nothing for it.",
                  "At worst they are worth 10 × 8 = 80 cr, and the assets and the result are 520 − 80 = 440 cr lower.",
                  "Vega took no credits for it. At worst it is worth 90 cr, and the assets are 500 − 90 = 410 cr lower. So are they if the hauler stands at 500 cr in the opening of the books.")
        ship, supply = {"lot": "ship-1", "item": "hauler", "amount": str(cr(500))}, [{"item": "plate", "place": place, "designation": "supply"} for place in ("aurora", "borealis")]
        ore, seen = goods("ore", 20, 20, place="aurora"), [fleet(20 * DAY, **{"1": "1"})]
        help_ = event("h", "spend", DAY + HOUR, {"by": [CASH], "into": [{"to": "job-1", "as": "fee", "amount": str(cr(500))}]}, place="aurora", party="pilot-5")
        made = event("y", "yield", 2 * DAY, {"used": [goods("ore", 20)], "goods": [goods("plate", 10)], "final": True, "to": {"place": "aurora"}}, lot="job-1", place="aurora")
        swapped = event("s", "buy", 2 * DAY, {"plant": [{"lot": "ship-1", "item": "hauler"}], "give": [goods("crate", 10)]}, place="aurora", party="vega")
        parcel = event("p", "begin", DAY + HOUR, {"as": "parcel", "goods": [goods("plate", 10)], "from": {"place": "aurora"}, "cash": [{"place": "treasury", "amount": str(cr(420))}]}, lot="crate-1", party="pilot-5")
        freight = event("f", "spend", 2 * DAY, {"by": [{"as": "escrow", "amount": str(cr(420))}], "into": [{"to": "crate-1", "as": "freight"}]}, lot="crate-1")
        landed = event("y", "yield", 2 * DAY, {"goods": [goods("plate", 10)], "to": {"place": "borealis"}, "final": True}, lot="crate-1")
        shelf = lambda place: [use("u", 3 * DAY, "plate", 5, "supplies", place=place), event("shelf", "count", 20 * DAY, {"goods": [goods("plate", 5)]}, place=place)]
        bought = lambda party: [begins(600), event("b", "buy", DAY, {"plant": [ship], "by": [CASH]}, place="aurora", party=party), *seen]
        ways = {"vega": (100, bought("vega")), "stranger-1": (100, bought("stranger-1")), "pilot-5": (100, bought("pilot-5")),
                "right": (100, [begins(600), event("r", "pay", DAY, {"from": [cash(500)], "to": [{"as": "right", "lot": "berth-1"}]}, party="pilot-5")]),
                "brought in": (600, [begins(600), event("g", "gain", DAY, {"how": "contributed", "plant": [ship]}, place="aurora", party="pilot-5"), *seen]),
                "swap": (100, [begins(600), buy("b", DAY, "crate", 10, 500, party="pilot-5"), swapped, *seen]),
                "opening": (600, [event("start", "open", 0, {"balances": [cash(600)], "plant": [{**ship, "place": "aurora"}]}), *seen]),
                "help": (100, [begins(600, ore), begin("j", DAY, "job", "job-1", "aurora", goods("ore", 20)), help_, made, *shelf("aurora")]),
                "freight": (100, [begins(600), buy("b", DAY, "plate", 10, 80), parcel, freight, landed, *shelf("borealis")])}
        asks = [quote("hauler", "ask", 90, 1, 20 * DAY)] + [quote("plate", "ask", 8, 20, 20 * DAY, place=place) for place in ("aurora", "borealis")]
        found = {}
        for way, (left, rows) in ways.items():
            for quotes in (asks, []):
                self.close(*rows, count("c", 20 * DAY, left), quotes=quotes, uses=supply, days=20)
                self.assertEqual(self.holds("cash"), cr(left), way)
                untested = sum(int(row["amount"]) for row in self.statement["notes"] if "price-not-tested" in (row["kind"], row.get("side")))
                found[way, len(quotes)] = [int(self.answer("solvent")["low"]) - cr(left), int(self.answer("earned")["low"]) - self.net(), untested]
        for name, first, last in (("dear at the end", 90, 480), ("dear at first", 480, 90)):
            self.close(*ways["stranger-1"][1], count("c", 20 * DAY, 100), quotes=[quote("hauler", "ask", first, 1, DAY), quote("hauler", "ask", last, 1, 20 * DAY)], days=20)
            found[name] = [int(self.answer("solvent")["low"]) - cr(100), int(self.answer("earned")["low"]) - self.net()]
        self.settles("D97", found, {"dear at the end": [cr(90), -cr(410)], "dear at first": [cr(480), -cr(20)], ("vega", 3): [cr(500), 0, 0], ("vega", 0): [cr(500), 0, 0], ("stranger-1", 3): [cr(90), -cr(410), 0], ("stranger-1", 0): [cr(500), 0, cr(500)],
                                    ("pilot-5", 3): [cr(90), -cr(410), 0], ("pilot-5", 0): [0, -cr(500), 0], ("right", 3): [0, -cr(500), 0], ("right", 0): [0, -cr(500), 0],
                                    ("brought in", 3): [cr(90), 0, 0], ("brought in", 0): [0, 0, 0], ("swap", 3): [cr(90), -cr(410), 0], ("swap", 0): [0, -cr(500), 0],
                                    ("opening", 3): [cr(90), 0, 0], ("opening", 0): [cr(500), 0, cr(500)], ("help", 3): [cr(40), -cr(260 - 40), 0], ("help", 0): [cr(10), -cr(250), cr(10)],
                                    ("freight", 3): [cr(40), -cr(250 - 40), 0], ("freight", 0): [cr(40), -cr(250 - 40), 0]})

    def test_805_an_opening_that_nobody_can_show(self):
        self.says(805, "At worst there was no hauler, and the loan is real: 100 − 300 = −200 cr.")
        first = event("start", "open", 0, {"balances": [cash(100), line("borrowed", 300, lot="loan-1", party="vega")],
                                           "plant": [{"lot": "ship-1", "item": "hauler", "place": "aurora", "amount": str(cr(500))}]})
        found = []
        for evidence in (["receipt"], []):
            self.close({**first, "evidence": evidence}, count("c", 7 * DAY, 100), fleet(7 * DAY, **{"1": "1"}))
            found.append([int(self.answer("solvent")[end]) for end in ("low", "value", "high")])
        self.assertEqual(found.pop(0), [cr(300)] * 3)
        self.says(203, "Money that somebody saw only later was found.")
        owing = event("start", "open", 0, {"balances": [cash(100), line("borrowed", 300, lot="loan-1", party="vega")]})
        purse = {"balances": [{"as": "cash", "place": "purse", "amount": str(cr(500))}]}
        seen = lambda name, time: event(name, "count", time, {"cash": [{"place": "purse", "amount": str(cr(500))}]})
        for opened, looked in ((3 * DAY, 3 * DAY), (0, 3 * DAY), (0, DAY // 2)):
            more = {**event("more", "open", opened, purse, known=looked), "observedMs": str(looked)}
            self.close(owing, more, seen("p", looked), seen("q", 7 * DAY), count("c", 7 * DAY, 100))
            found.append([int(self.answer("solvent")[end]) for end in ("low", "value")])
        late, fresh = [cr(100 - 300), cr(100 + 500 - 300)], [cr(100 + 500 - 300)] * 2
        self.settles("D98", found, [[cr(100 - 300), cr(300), cr(300)], late, late, fresh])

    def test_805_sold_on_the_last_day(self):
        self.says(805, "At worst nobody pays: the gain becomes 420 − 500 = −80 cr, and the assets are 500 cr lower.")
        first = event("start", "open", 0, {"balances": [cash(1000), line("borrowed", 1300, lot="loan-1", party="vega")],
                                           "plant": [{"lot": "ship-1", "item": "hauler", "place": "aurora", "amount": str(cr(80))}]})
        promised = event("s", "sell", 6 * DAY, {"plant": [{"lot": "ship-1", "amount": str(cr(500))}], "by": [line("receivable", 500, lot="bill-1")]}, place="aurora", party="pilot-5")
        self.close(first, promised, count("c", 7 * DAY, 1000))
        self.assertEqual([self.net(), self.holds("receivables")], [cr(420), cr(500)])
        self.settles("D75", [int(self.answer(name)["low"]) for name in ("earned", "solvent")], [cr(420 - 500), cr(1000 + 500 - 1300 - 500)])

    def test_805_a_sale_on_own_money(self):
        self.says(805, "The sale brought nothing, the loan does not come back, and 420 − 500 = −80 cr. With a loan of 100 cr it would be 420 − 100 = +320 cr, and the answer would stand.",
                  "What it paid since it got that money, and within the idle limit ([318]) before that, came out of it, up to its sum and the earliest sale first.")
        plates, sold = goods("plate", 10, 80, place="aurora"), sell("s", 3 * DAY, "plate", 10, 500, party="vega", purpose="shop")
        repaid = event("r", "collect", 6 * DAY, {"from": [{"as": "lent", "lot": "claim-1"}], "to": [cash(500)]}, party="vega")
        found = []
        for word, much, day, *more in (("lent", 500, DAY), ("right", 500, DAY), ("lent", 500, 5 * DAY), ("lent", 100, DAY), ("lent", 500, DAY, repaid)):
            given = event("l", "pay", day, {"from": [CASH], "to": [line(word, much, lot="claim-1")]}, party="vega")
            self.close(begins(1000, plates), given, sold, *more, count("c", 7 * DAY, 1000 + 500 - (0 if more else much)), purposes=[purpose("shop", "standing", "earn")])
            self.assertEqual(self.net(), cr(500 - 80))
            found.append([*self.both_ways("shop")[1:], *([int(self.answer(name)[end]) // 100 for end in ("low", "high")] for name in ("earned", "solvent"))])
        self.assertEqual(found.pop(), [[420, 420]] * 3 + [[1500, 1500]])
        self.says(805, "At worst it was the group's own money that came back: 420 − 500 = −80 cr for the shop, and no cost for recruiting. The group gave plates away for 80 cr either way.")
        for day in (DAY, 5 * DAY):
            aid = event("a", "spend", day, {"by": [CASH], "into": [line("aid", 500)]}, party="vega", purpose="recruiting")
            self.close(begins(1000, plates), aid, sold, count("c", 7 * DAY, 1000), purposes=[purpose("shop", "standing", "earn"), purpose("recruiting", "standing", "serve", newcomers=1)])
            self.assertEqual([int(self.answer("earned")[end]) // 100 for end in ("low", "value", "high")], [420 - 500] * 3)
            found.append(list(self.both_ways("shop")[1:]))
        self.settles("E17", found, [[[-80, 420]] * 3 + [[1000, 1500]]] * 3 + [[[320, 420]] * 3 + [[1400, 1500]]] + [[[-80, 420]] * 2] * 2)

    def test_805_owes_more_than_it_ever_paid(self):
        self.says(805, "At worst nothing comes, and 420 − 500 = −80 cr. Had Vega paid 500 cr for other goods, at once or in parts, the answer would stand.")
        claim, plates = line("receivable", 500, lot="bill-1"), goods("plate", 10, 80, place="aurora")
        sold = event("s", "sell", 6 * DAY, {"goods": [goods("plate", 10, 500)], "by": [claim]}, place="aurora", party="vega", purpose="shop")
        came = event("c", "collect", 7 * DAY + HOUR, {"from": [claim], "to": [cash(500)]}, party="vega")
        found = []
        for before, *more in (((),), ((5,),), ((500,),), ((300, 200),), ((), came)):
            self.close(begins(1000, plates), *[earn(f"w{day}", day * DAY, paid) for day, paid in enumerate(before, 1)], sold, *more, count("k", 7 * DAY, 1000 + sum(before)),
                       purposes=[purpose("shop", "standing", "earn")], quotes=[quote("plate", "bid", 50, 10, 6 * DAY)])
            self.assertEqual(self.net(), cr(420 + sum(before)))
            found.append([*self.both_ways("shop")[1:], [int(self.answer("earned")[end]) // 100 for end in ("low", "high")]])
        self.assertEqual(found[2:], [[[420, 420]] * 2 + [[920, 920]]] * 2 + [[[420, 420]] * 3])
        self.settles("E59", found[:2], [[[-80, 420]] * 3, [[-80, 420]] * 2 + [[-75, 425]]])

    def test_805_an_old_bill_of_the_opening(self):
        self.says(805, "What it paid on an old bill of the opening counts too.")
        first = event("start", "open", 0, {"balances": [cash(1000), line("receivable", 200, lot="claim-0", party="vega")]})
        paid = event("old", "collect", HOUR, {"from": [line("receivable", 200, lot="claim-0")], "to": [cash(200)]}, party="vega")
        berth = event("a", "earn", DAY, {"services": [{"as": "berth"}], "by": [line("receivable", 50, lot="claim-1")]}, place="aurora", party="vega", purpose="shop")
        self.close(first, paid, berth, count("c", 7 * DAY, 1200), purposes=[purpose("shop", "standing", "earn")])
        self.settles("E75", [*self.both_ways("shop")[1:], self.both_ends("earned")], [[50, 50]] * 3)

    def test_805_more_than_five_that_meet(self):
        self.says(805, "Where more of them meet, the report says how many: the rounds can miss a case there")
        kinds = []
        for many in (5, 7):
            typed = [{**sell(f"s{number}", number * 12 * HOUR, "plate", 2, 10, purpose="shop"), "evidence": []} for number in range(1, many + 1)]
            self.close(begins(1000, goods("plate", 20, 40, place="aurora")), *typed, count("c", 7 * DAY, 1000 + 10 * many), shelf(plate=20 - 2 * many), purposes=[purpose("shop", "standing", "earn")])
            kinds.append({note["kind"] for note in self.statement["notes"]})
        self.settles("E77", bool(kinds[1] - kinds[0]), True)

    def test_805_dear_both_ways(self):
        self.says(805, "At worst the smaller sum only went to and fro: 120 − 140 = −20 cr, and the hauler has cost 240 − 140 = 100 cr.", "Both were agreed apart")
        plates, sold = goods("plate", 10, 80, place="aurora"), sell("s", 2 * DAY, "plate", 10, 200, party="vega", purpose="shop")
        hull = lambda amount: event("h", "buy", 4 * DAY, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": str(cr(amount))}], "by": [CASH]}, place="aurora", party="vega")
        prices = lambda bid, ask: [quote("plate", "bid", bid, 10, 2 * DAY), quote("hauler", "ask", ask, 1, 4 * DAY)]
        found = []
        for paid, bid, ask in ((240, 5, 100), (240, 20, 100), (240, 5, 240), (120, 5, 100)):
            self.close(begins(1000, plates), sold, hull(paid), fleet(7 * DAY, **{"1": "1"}), count("c", 7 * DAY, 1000 + 200 - paid), purposes=[purpose("shop", "standing", "earn")], quotes=prices(bid, ask))
            self.assertEqual(self.net(), cr(200 - 80))
            found.append([*self.both_ways("shop")[1:], [int(self.answer("earned")[end]) // 100 for end in ("low", "high")]])
        self.assertEqual(found[1:3], [[[120, 120]] * 3] * 2)
        self.settles("E58", [found[0], found[3]], [[[-20, 120]] * 3, [[100, 120]] * 3])

    def test_805_plates_with_a_friend(self):
        self.says(805, "| What a related or unknown party owes the group or holds for it, as far as nothing came by the cutoff | It never comes.")
        first = event("start", "open", 0, {"balances": [cash(100), line("borrowed", 150, lot="loan-1", party="vega")], "goods": [goods("plate", 10, 100, place="aurora")]})
        kept = begin("p", 6 * DAY, "parcel", "parcel-1", "aurora", goods("plate", 10), party="pilot-5")
        self.close(first, kept, count("c", 7 * DAY, 100))
        self.assertEqual([self.net(), self.pile("plate")["states"]["away"], int(self.answer("solvent")["value"])], [0, "10", cr(100 + 100 - 150)])
        self.settles("D75", int(self.answer("solvent")["low"]), cr(100 - 150))

    def test_805_nobody_bids(self):
        self.says(805, "At worst that stays so, 100 − 150 = −50 cr, and the answer is open.")
        first = event("start", "open", 0, {"balances": [cash(100), line("borrowed", 150, lot="loan-1", party="vega")], "goods": [goods("plate", 10, 100, place="aurora")]})
        seen = [count("c", 7 * DAY, 100), event("shelf", "count", 7 * DAY, {"goods": [goods("plate", 10)]}, place="aurora")]
        self.close(first, *seen, quotes=[quote("plate", "bid", 10, 10, 7 * DAY)])
        self.assertEqual([int(self.answer("solvent")[end]) for end in ("low", "value")], [cr(50)] * 2)
        self.close(first, *seen)
        self.assertEqual([self.net(), int(self.answer("solvent")["value"])], [0, cr(100 + 100 - 150)])
        self.assertEqual([int(self.answer("solvent")["low"]), self.statement["status"]], [cr(100 - 150), "provisional"])
        self.says(805, "What nobody tested does not count here: its cost is certain, and only its worth is open.")
        self.close(begins(100, goods("plate", 10, 100, place="aurora")), *seen)
        self.assertEqual([int(self.answer("solvent")["low"]), self.statement["status"]], [cr(100), "closed"])

    def one_night(self, *more, known=8, party="pilot-5", word="contributed", **choices):
        first = event("start", "open", 0, {"balances": [cash(100), line("borrowed", 300, lot="loan-1", party="vega")]})
        paid = event("in", "collect", 7 * DAY - HOUR, {"from": [line(word, 500)], "to": [CASH]}, party=party)
        self.close(first, paid, count("c", 7 * DAY, 600), *more, period={"fromMs": "0", "toMs": str(7 * DAY), "knownByMs": str(known * DAY)}, **choices)
        return [int(self.answer(name)["low"]) for name in ("solvent", "pays-debts")]

    def test_805_paid_in_at_the_last_moment(self):
        self.says(805, "| What came within the idle limit ([318]) before the end, or after it up to the cutoff to pay a claim: all that anybody paid in ([312]), also who joined, and all that a related or unknown party paid or gave up beyond independent prices ([403]). A friend's low price counts once the goods are sold, used or lost |",
                  "At worst the pilot leaves after the report and takes the money along. Then 100 − 300 = −200 cr.")
        found = {giver: self.one_night(party=giver) for giver in ("pilot-5", "stranger-1", "pilot-2", "lantern")}
        self.says(805, "The same goes for 500 cr that a friend pays as insurance.")
        found.update({f"insurance of {giver}": self.one_night(party=giver, word="recovery") for giver in ("pilot-5", "stranger-1")})
        self.settles("D76", found, {giver: [cr(100 + 500 - 300 - 500)] * 2 for giver in found})

    def test_805_a_dear_ship_for_one_night(self):
        self.says(805, "At worst 500 − 90 = 410 cr go back, and 300 − 410 = −110 cr.")
        first = event("start", "open", 0, {"balances": [cash(100), line("borrowed", 300, lot="loan-1", party="vega")],
                                           "plant": [{"lot": "ship-1", "item": "hauler", "place": "aurora", "amount": str(cr(80))}]})
        paid = event("s", "sell", 7 * DAY - HOUR, {"plant": [{"lot": "ship-1", "amount": str(cr(500))}], "by": [CASH]}, place="aurora", party="pilot-5")
        self.close(first, paid, count("c", 7 * DAY, 600), quotes=[quote("hauler", "bid", 90, 1, 7 * DAY)])
        self.assertEqual([self.net(), int(self.answer("solvent")["value"])], [cr(500 - 80), cr(100 + 500 - 300)])
        self.settles("D79", [int(self.answer(name)["low"]) for name in ("earned", "solvent", "pays-debts")], [cr(420), cr(300 - 410), cr(300 - 410)])

    def test_805_a_dear_ship_paid_after_the_end(self):
        self.says(805, "A promise on day 7 that is paid on day 8, before the cutoff, changes nothing in that.")
        first = event("start", "open", 0, {"balances": [cash(100), line("borrowed", 300, lot="loan-1", party="vega")],
                                           "plant": [{"lot": "ship-1", "item": "hauler", "place": "aurora", "amount": str(cr(80))}]})
        sold = event("s", "sell", 7 * DAY - HOUR, {"plant": [{"lot": "ship-1", "amount": str(cr(500))}], "by": [line("receivable", 500, lot="claim-1")]}, place="aurora", party="pilot-5")
        paid = event("p", "collect", 7 * DAY + HOUR, {"from": [line("receivable", 500, lot="claim-1")], "to": [CASH]}, party="pilot-5")
        self.close(first, sold, paid, count("c", 7 * DAY, 100), quotes=[quote("hauler", "bid", 90, 1, 7 * DAY)])
        self.settles("D90", [int(self.answer("solvent")[key]) for key in ("value", "low")], [cr(300), cr(300 - 410)])

    def test_805_an_entry_without_a_record(self):
        self.says(805, "| Entry, correction ([204]) or result without a record, or that somebody only asserts | It did not happen, and the counts stand ((14)). Of an opening, every debt was there, and of the assets only the money that was counted since | It happened |")
        told = {**sell("s", DAY, "plate", 10, 200, party="kestrel"), "evidence": []}
        self.close(begins(1000), buy("b", HOUR, "plate", 10, 80), told, count("c", 7 * DAY, 1000 - 80 + 200), shelf(plate=10))
        self.settles("D91", [int(self.answer("earned")[end]) for end in ("low", "value")], [0, cr(200 - 80)])

    def test_805_a_sale_that_nobody_can_show(self):
        self.says(805, "Then the count misses ten of them and finds 76 cr that have to go back: 60 − 80 = −20 cr. The verdict is `unknown`, as it is if nobody types anything. It is the same if somebody types that the watch used them up.",
                  "What a count misses or finds there, and what nobody counted there, is open too ([203]).", "An entry that nobody can show never makes an answer surer than silence.")
        water, plates, typed = earn("e", HOUR, 60, purpose="shop"), buy("b", DAY, "plate", 10, 80, purpose="shop"), lambda row: {**row, "evidence": []}
        away = lambda word, **at: event("s", "use", 2 * DAY, {"goods": [goods("plate", 10)], "from": {"place": "aurora"}, "into": [{"as": word}]}, place="aurora", purpose="watch", **at)
        sold, taken = sell("s", 2 * DAY, "plate", 10, 76, purpose="shop"), buy("s", 2 * DAY, "crate", 10, 100, purpose="watch")
        empty, purse, gone = shelf(plate=0), lambda amount: count("c", 7 * DAY, amount), [[-20, 60], [980, 1060], [-20, 60]]
        found = []
        for before, last, seen, right in (([plates], sold, [empty, purse(1056)], [[-20, 136], [980, 1136], [-20, 60]]), ([plates], sold, [purse(1056)], [[-20, 136], [980, 1136], [-20, 60]]),
                                          ([plates], away("supplies"), [empty, purse(980)], gone), ([plates], away("aid", party="vega"), [empty, purse(980)], gone),
                                          ([], taken, [shelf(crate=10), purse(960)], [[-40, 60], [960, 1060], [60, 60]])):
            ends = []
            for told in ([typed(last)], [last], []):
                self.close(begins(1000), water, *before, *told, *seen, purposes=[purpose("shop", "standing", "earn"), purpose("watch", "standing", "defend", days=7)])
                ends.append([self.both_ends(name) for name in ("earned", "solvent", "pays:purpose:shop")])
            self.assertEqual([[min(with_it[0], without[0]), max(with_it[1], without[1])] for with_it, without in zip(*ends[1:])], right)
            found.append((ends[0], right))
        self.settles("E72", *map(list, zip(*found)))

    def test_805_the_only_sale(self):
        self.says(805, "The verdict counts, not the amount: a purpose that may have sold nothing does not surely pay ([607] (6)).",
                  "Then the shop has 5 cr, which is more, but it sold nothing. A purpose that sold nothing does not pay ([607] (6)), so the verdict is `unknown`.")
        works, bought = [purpose("shop", "standing", "earn")], buy("b", HOUR, "plate", 10, 80, purpose="shop")
        rent, bare, words = spend("r", DAY, "upkeep", 30, purpose="shop"), lambda row: {**row, "evidence": []}, []
        for rows, cashed in (([bought, sell("s", DAY, "plate", 10, 200, purpose="shop")], 120), ([rent], -30), ([bare(rent)], -30)):
            self.close(begins(1000), *rows, count("c", 7 * DAY, 1000 + cashed), purposes=works)
            words.append(self.verdict("shop"))
        self.assertEqual(words, ["pays", "costs", "unknown"])
        sold, gift = sell("s", 2 * DAY, "plate", 10, 76, purpose="shop"), event("h", "collect", DAY, {"from": [line("support", 5)], "to": [CASH]}, party="vega", purpose="shop")
        found = []
        for rows, left in (([sold], 0), ([], 10), ([bare(sold)], 10)):
            self.close(begins(1000), bought, gift, *rows, shelf(plate=left), purposes=works)
            found.append((self.verdict("shop"), self.both_ways("shop")[1], self.answer("pays:purpose:shop")["firm"]))
        self.assertEqual([row[:2] for row in found], [("pays", [1, 1]), ("quiet", [5, 5]), ("unknown", [1, 5])])
        nameless = event("n", "sell", 2 * DAY, {"goods": [goods("plate", 10, 80)], "by": [CASH]}, place="aurora", party="vega")
        self.close(begins(1000), bought, nameless, shelf(plate=0), purposes=works)
        self.assertEqual(self.both_ways("shop"), ("unknown", [0, 0], [0, 0]))
        self.settles("E54", [*(firm for *_, firm in found), self.answer("pays:purpose:shop")["firm"]], [True, True, False, False])

    def test_805_a_receipt_that_explains_a_count(self):
        self.says(805, "Before day 1 there was no water that could leave. If the receipt belongs to another period, at worst the 3 are lost: 100 − 18 = +82 cr. The shop `pays` for certain.",
                  "Goods cannot leave before they came: a moment at which the books would run short ([203] (7)) counts only if they would at every moment.")
        late = {**sell("s", DAY, "water", 3, 6, purpose="shop"), "effectiveMs": None, "observedMs": str(6 * DAY), "admittedMs": str(6 * DAY)}
        found = []
        for left in (5, 2, 0):
            self.close(begins(1000), earn("e", HOUR, 100, purpose="shop"), buy("b", DAY, "water", 5, 30, purpose="shop"), late, shelf(water=left), purposes=[purpose("shop", "standing", "earn")])
            found.append(self.both_ways("shop"))
        self.assertEqual(found.pop(0), ("pays", [88, 100], [88, 100]))
        self.settles("E73", found, [("pays", [82, 100], [82, 100]), ("pays", [70, 100], [70, 100])])

    def test_103_2_the_parts_of_a_loss(self):
        self.says("103.2", "An amount made of parts, such as the kinds of cost in a job, is shared as a whole first. Then its parts follow, by running totals over what each of them still holds.")
        self.close(begins(1000), buy("b1", HOUR, "crate", 15, 75, purpose="shop"), buy("b2", 2 * HOUR, "crate", 20, 60, purpose="order-1"),
                   event("x", "lose", DAY, {"cause": "raid", "goods": [goods("crate", 19)]}, place="aurora"), count("c", 7 * DAY, 865), shelf(crate=16),
                   purposes=[purpose("shop", "standing", "earn"), purpose("order-1", "order", "earn")])
        both = lambda: [[int(row["result"]) for name in ("shop", "order-1") for row in self.flows["purposes"] if row["id"] == name], [int(self.answer(f"pays:purpose:{name}")["value"]) for name in ("shop", "order-1")]]
        found = [both()]
        self.says("103.2", "Where no order is given, sort by name.")
        for first, second in (("shop", "order-1"), ("order-1", "shop")):
            self.close(begins(1000), buy("b1", HOUR, "crate", 10, "0.15", purpose=first), buy("b2", 2 * HOUR, "crate", 10, "0.15", purpose=second),
                       event("x", "lose", DAY, {"cause": "raid", "goods": [goods("crate", 2)]}, place="aurora"), shelf(crate=18),
                       purposes=[purpose("shop", "standing", "earn"), purpose("order-1", "order", "earn")])
            found.append(both())
        want = [[-4072, -3257], [-1, -2], [-1, -2]]
        self.assertEqual([flow for flow, _ in found], want)
        self.settles("E16", [close for _, close in found], want)

    def test_607_the_way_out(self):
        self.says(607, "The order began with its approval, so the fuel may have been for it: 60 − 40 − 25 = −5 cr. The verdict is `unknown`.")
        who, found = {"actor": "pilot-1", "purpose": "order-1"}, []
        fuel = spend("f", 2 * DAY, "fuel", 25, actor="pilot-1")
        for day in (None, 3 * DAY, DAY):
            approved = [{"revision": 1, "effectiveMs": str(day), "admittedMs": str(day), "status": "active", "officer": "pilot-1", "authority": "vote-1", "ceiling": None}] if day else []
            self.close(begins(1000), fuel, buy("b", 3 * DAY, "crate", 10, 40, **who), sell("s", 4 * DAY, "crate", 10, 60, **who), count("c", 7 * DAY, 995),
                       purposes=[{**purpose("order-1", "order", "earn"), "revisions": approved}])
            found.append(self.both_ways("order-1"))
        self.assertEqual(found[:2], [("pays", [20, 20], [20, 20])] * 2)
        self.settles("E13", found[2], ("unknown", [-5, 20], [-5, 20]))

    def test_108_the_one_who_counted(self):
        self.says(108, "Who counts something, writes down its value or gives up looking for it is not the one who lost it. The actor of such an entry is the pilot whose own place it is, or nobody.")
        who, crates, found = {"actor": "pilot-1"}, goods("crate", 10, 80, place="aurora"), []
        tell = lambda told: {**told, "at": {**told["at"], **who}}
        off = event("w", "impair", 5 * DAY, {"cause": "price", "goods": [goods("crate", 10, 40)]}, place="aurora")
        extra = event("m", "gap", 5 * DAY, {"how": "found", "cash": [{"place": "treasury", "amount": str(cr(31))}]})
        hole = event("h", "gap", 2 * DAY, {"how": "missing", "goods": [goods("crate", 5)]}, place="aurora")
        given_up = event("u", "lose", 5 * DAY, {"cause": "shrinkage", "goods": [goods("crate", 5, of="h")]}, place="aurora")
        for cashed, *told in ((20, shelf(crate=5, water=0)), (20, off, shelf(crate=10, water=0)), (51, extra, shelf(crate=10, water=0)), (20, hole, given_up, shelf(crate=5, water=0))):
            for sign in (lambda row: row, tell):
                self.close(begins(1000, crates), buy("b", 2 * HOUR, "water", 10, 40, purpose="shop", **who), sell("s", 3 * HOUR, "water", 10, 60, purpose="shop", **who), *map(sign, told),
                           count("c", 7 * DAY, 1000 + cashed), purposes=[purpose("shop", "standing", "earn")])
                found.append((self.both_ways("shop"), [int(pilot["cost"]) for pilot in self.flows["pilots"]]))
        plain = (("pays", [20, 20], [20, 20]), [cr(40)])
        self.assertEqual(found[::2], [plain] * 4)
        self.settles("E14", found[1::2], [plain] * 4)

    def test_607_a_patron_alone(self):
        self.says(607, "If no guest pays anything, the patron alone does not make it pay: the shop is `quiet`, or `costs` once it has used something.")
        helps = event("p", "collect", DAY, {"from": [line("support", 39)], "to": [CASH]}, party="vega", purpose="shop")
        found = []
        for rows in ([helps], [helps, spend("r", DAY, "upkeep", 30, purpose="shop")], [helps, earn("e", DAY, 1, purpose="shop")]):
            self.close(begins(1000), *rows, purposes=[purpose("shop", "standing", "earn")])
            found.append((self.verdict("shop"), self.same_verdict("shop")))
        self.assertEqual([verdict for verdict, _ in found], ["quiet", "costs", "pays"])
        self.settles("E03", [same for _, same in found], [True] * 3)

    def weeks(self, many):
        draw, works = random.Random(607), [purpose("shop", "standing", "earn"), purpose("order-1", "order", "earn")]
        friends = [{"id": name, "kind": kind} for name, kind in {**PARTIES, "pilot-6": "related"}.items()]
        for _ in range(many):
            rows = week(draw)
            self.shown = all(row["evidence"] for row in rows)
            self.close(*rows, purposes=works, parties=friends, quotes=[
                quote(item, side, draw.randint(1, 9), 100 if side == "ask" else draw.choice((3, 10, 50)), draw.randint(0, 6) * DAY) for item in ("plate", "crate") for side in ("bid", "ask") for _ in range(draw.randint(0, 3))])
            blind = {shift["verdict"] for doubt in self.statement["doubts"] for shift in doubt["shifts"] if doubt["kind"] in ("uncounted", "impairment-indicated")} if needs_code("E12") else ()
            yield from (work for work in self.flows["purposes"] if work["id"] is not None and f"pays:purpose:{work['id']}" not in blind)

    def test_607_one_verdict_in_both_reports(self):
        self.says(607, "Every report that names the verdict of a purpose gives this one.")
        seen, differ = set(), 0
        for work in self.weeks(60):
            seen.add(work["verdict"])
            if (work["verdict"] != "quiet" or not needs_code("E36")) and (self.shown or not needs_code("E26")):
                differ += not self.same_verdict(work["id"])
        self.assertEqual(seen, {"pays", "costs", "quiet", "unfinished", "unknown"})
        self.settles("E03", differ, 0)

    def test_607_nothing_sold_and_nothing_used(self):
        self.says(607, "If it has fed nobody, the tree goes on.", "| Lie on a shelf, are only set aside ([302]) or on their way, or came back ([317] (6)) | No |")
        help_ = event("a", "collect", DAY, {"from": [line("support", 5)], "to": [CASH]}, party="vega", purpose="shop")
        crates, found = buy("b", 3 * DAY, "crate", 10, 60, purpose="shop"), []
        for rows, cashed, left in (([crates], 940, 10), ([crates, use("u", 5 * DAY, "crate", 4, "upkeep", purpose="order-1")], 940, 6), ([help_], 1005, 0), ([{**help_, "evidence": []}], 1005, 0)):
            self.close(begins(1000), *rows, count("c", 7 * DAY, cashed), shelf(crate=left), purposes=[purpose("shop", "standing", "earn"), purpose("order-1", "order", "earn")])
            found.append([self.verdict("shop"), self.answer("pays:purpose:shop")["answer"], self.answer("pays:purpose:shop")["firm"]])
        self.assertEqual(found[:3], [["quiet", "quiet", True], ["feeds", "feeds", True], ["quiet", "quiet", True]])
        self.settles("E36", found[3], ["quiet", "quiet", True])

    def fed(self, *rows, left=7, away=0):
        seen = [shelf(crate=left), event("away", "count", 7 * DAY, {"goods": [goods("crate", away)]}, place="borealis")]
        self.close(begins(1000), buy("b", HOUR, "crate", 10, 60, purpose="shop"), *rows, *seen, purposes=[purpose("shop", "standing", "earn"), purpose("order-1", "standing", "earn")])
        return [self.verdict("shop"), self.answer("pays:purpose:shop")["answer"]]

    def test_607_whom_a_purpose_feeds(self):
        self.says(607, "| Were used, sold, given away, built in or put into a job that runs, for another purpose or for none | Yes |",
                  "| Were brought to another place by the purpose itself | Yes. Its work ends there |")
        part, order = goods("crate", 3), {"purpose": "order-1"}
        job, ask = (begin("j", DAY, word, f"{word}-1", "aurora", part, **order) for word in ("job", "ask"))
        carries = lambda who: event("m", "move", DAY, {"goods": [part], "from": {"place": "aurora"}, "to": {"place": "borealis"}}, purpose=who)
        for rows, found in (([], {"left": 10}), ([job, on_the_list("job-1", "crate", 3)], {}), ([ask, on_the_list("ask-1", "crate", 3)], {}), ([carries("order-1")], {"away": 3})):
            self.assertEqual(self.fed(*rows, **found), ["quiet", "quiet"])
        for rows, found in (([sell("s", DAY, "crate", 3, 30, **order)], {}), ([use("u", DAY, "crate", 3, "supplies", **order)], {}), ([use("u", DAY, "crate", 3, "aid", **order)], {}), ([carries("shop")], {"away": 3})):
            self.assertEqual(self.fed(*rows, **found), ["feeds", "feeds"])
        runs = event("w", "use", 2 * DAY, {"goods": [part], "from": {"lot": "job-1"}}, lot="job-1")
        self.settles("E61", self.fed(job, runs), ["feeds", "feeds"])

    def test_607_goods_that_are_back_feed_nobody(self):
        self.says(607, "or came back ([317] (6)) | No |")
        sold = sell("s", DAY, "crate", 3, 30, purpose="order-1")
        self.assertEqual(self.fed(sold, buy("r", 3 * DAY, "crate", 3, 27, party="kestrel", purpose="order-1"), left=10), ["feeds", "feeds"])
        back = self.fed(sold, buy("r", 3 * DAY, "crate", 3, 27, party="vega", purpose="order-1"), left=10)
        self.assertEqual([self.net(), self.pile("crate")["cost"]], [cr(30 - 27), str(cr(60))])
        self.settles("E60", back, ["quiet", "quiet"])

    def test_607_what_a_watch_shows(self):
        self.says(607, "| Hours on watch | 0 | 12 |", "| Used, cr | 0 | 20 |", "| Lost to raiders at Quarry, cr | 64 | 9 |", "| What one raid there could cost, cr | 85 | 90 |")
        self.says(507, "Without an independent price, use the carrying amount and say so.")
        week, at = 7 * DAY, {"place": "quarry"}
        raid = lambda name, time, units: event(name, "lose", time, {"cause": "raid", "goods": [goods("ore", units)]}, **at)
        rows = [begins(1000, goods("ore", 149, 149, **at)), raid("r1", DAY, 64), raid("r2", week + DAY, 9), buy("m", week + 4 * DAY, "ore", 14, 14, **at),
                buy("b", week + 2 * DAY, "fuel", 20, 20, **at), use("f", week + 3 * DAY, "fuel", 20, "fuel", purpose="quarry-watch", **at),
                event("h", "work", week + 3 * DAY, {"time": [{"as": "work", "amount": str(12 * HOUR)}]}, actor="pilot-1", purpose="quarry-watch", **at),
                result("quarry-watch", week + 3 * DAY, "days", 3)]
        stakes = []
        for quotes in ([], [quote("ore", "ask", 2, 200, 2 * week - HOUR, "quarry")]):
            self.close(*rows, purposes=[purpose("quarry-watch", "standing", "defend", days=7)], quotes=quotes, period={"fromMs": str(week), "toMs": str(2 * week), "knownByMs": str(2 * week + DAY)})
            [watch] = [row["watch"] for row in self.flows["purposes"] if row["id"] == "quarry-watch"]
            told = [[int(turn["ownMs"]) // HOUR, *(int(turn[key]) // 100 for key in ("used", "lost"))] for turn in (watch["before"], watch["now"])]
            self.assertEqual([watch["places"], told, self.verdict("quarry-watch")], [["quarry"], [[0, 0, 64], [12, 20, 9]], "costs"])
            stakes.append([int(watch[turn]["stake"]["amount"]) // 100 for turn in ("before", "now")])
        self.assertEqual(stakes[0], [149 - 64, 149 - 64 - 9 + 14])
        self.settles("E65", stakes[1][1], 90 * 2)

    def test_801_time_that_passed(self):
        self.says(801, "Until then the profit is 20 − 4 = 16 cr at worst and 20 + 20 = 40 cr at best. Booked with the time of the end, it is 20 − 4 + 20 = 36 cr.")
        berth = event("a", "collect", 0, {"from": [line("unearned", 60, lot="berth-1", dueMs=str(30 * DAY), evenly=str(cr(60)))], "to": [CASH]}, place="aurora", party="vega", purpose="shop")
        loan = event("l", "collect", 6 * DAY, {"from": [line("borrowed", 100, lot="loan-1", dueMs=str(16 * DAY), evenly=str(cr(10)))], "to": [CASH]}, party="vega")
        booked = [event("i", "spend", 10 * DAY, {"by": [line("interest", 4, lot="loan-1")], "into": [line("interest", 4)]}, party="vega"),
                  event("e", "earn", 10 * DAY, {"services": [{"as": "berth"}], "by": [line("unearned", 20, lot="berth-1")]}, place="aurora", party="vega", purpose="shop")]
        found = []
        for more in (booked, []):
            self.close(begins(1000), berth, earn("w", DAY, 20, purpose="shop"), loan, *more, count("c", 10 * DAY, 1000 + 60 + 100 + 20), days=10, purposes=[purpose("shop", "standing", "earn")])
            found.append(self.both_ends("earned"))
        self.assertEqual(found.pop(0), [36, 36])
        self.settles("E78", found[0], [16, 40])

    def test_801_a_wider_end_is_named(self):
        self.says(801, "If it finds a wider end itself, it shows that one and names the purpose, because one of the two reports is wrong.")
        sale = {**sell("s", DAY, "crate", 10, 200, party="kestrel", purpose="shop"), "effectiveMs": None, "observedMs": str(DAY), "admittedMs": str(DAY)}
        self.close(begins(1000, goods("crate", 40, 320, place="aurora")), sale, buy("b", 3 * DAY, "crate", 10, 150, party="kestrel", purpose="shop"), shelf(crate=50), purposes=[purpose("shop", "standing", "earn")])
        _, flow, close = self.both_ways("shop")
        self.assertEqual(close, [0, 200 - 150])
        self.assertIsNotNone(self.flows["statement"])
        if flow == close:
            self.skipTest("Both reports have the same ends here")
        self.settles("E70", "shop" in json.dumps(self.flows["statement"]), True)

    def test_607_given_back_for_nothing(self):
        self.says(607, "What goes back where it came from takes its own origin first.")
        gift = event("g", "use", 2 * DAY, {"goods": [goods("plate", 20)], "from": {"place": "aurora"}, "into": [{"as": "aid"}]}, place="aurora", party="vega", purpose="shop")
        rows = [begins(1000, goods("plate", 30, 300, place="aurora")), buy("b", DAY, "plate", 30, 300, party="vega", purpose="shop"), gift,
                event("x", "lose", 3 * DAY, {"cause": "raid", "goods": [goods("plate", 10)]}, place="aurora"), earn("e", 5 * DAY, 400, party="kestrel", purpose="shop"), shelf(plate=30)]
        works, results = [purpose("shop", "standing", "earn")], []
        self.state(*rows, purposes=works)
        alone = json.loads(self.passes("flows", "journal", "policy", "--all"))
        results = [int(self.answer("pays:purpose:shop")["value"]), next(int(row["result"]) for row in alone["purposes"] if row["id"] == "shop")]
        self.settles("E71", results, [cr(400 - 200 - 100 * 10 // 40)] * 2)

    def test_805_one_range_in_both_reports(self):
        self.says(805, "What an open item loses at its worst belongs to the purpose that the thing came from, like any other loss ([607] (5)).")
        for work in self.weeks(60):
            said, sums = self.answer(f"pays:purpose:{work['id']}"), work["toDate"] or work
            if self.shown or not any(map(needs_code, ("E22", "E23", "E25", "E26"))):
                self.assertEqual([said["low"], said["value"], said["high"]], [work["range"]["low"], sums["result"], work["range"]["high"]], work["id"])

    def test_203_a_ship_that_nobody_saw_come(self):
        self.says(203, "The hauler was found at that moment, without a price: 100 − 0 = +100 cr \"at most\".", "The same holds for a ship, a facility or a job that nobody saw begin.")
        bought = event("b", "buy", DAY, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": str(cr(80))}], "by": [CASH]}, place="aurora", party="kestrel")
        sold = event("s", "sell", 2 * DAY, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": str(cr(100))}], "by": [CASH]}, place="aurora", party="vega")
        made = event("y", "yield", 2 * DAY, {"used": [goods("water", 10)], "goods": [goods("plate", 10)], "final": True, "to": {"place": "aurora"}}, lot="job-1")
        found = []
        for rows in ((bought, sold), ({**bought, "effectiveMs": None}, sold), (made,)):
            if self.refused(begins(1000), *rows):
                found.append("no report")
                continue
            self.close(begins(1000), *rows)
            found.append(self.net())
        self.assertEqual(found.pop(0), cr(100 - 80))
        self.settles("E32", found, [cr(100), 0])

    def test_203_a_count_without_a_record(self):
        self.says(203, "No answer of the game stands behind it, so the 100 cr were not checked.")
        told, read, early = {**count("c", 7 * DAY, 100), "evidence": []}, count("c", 7 * DAY, 100), count("early", DAY, 100)
        found = []
        for seen in ([read], [], [told], [early, told]):
            self.close(begins(100), *seen)
            found.append([int(self.answer("solvent")[end]) for end in ("low", "value", "high")])
        self.assertEqual(found[:2], [[cr(100)] * 3, [0, cr(100), cr(100)]])
        self.settles("D93", found[2:], [[0, cr(100), cr(100)]] * 2)

    def test_805_the_same_money_in_two_places(self):
        self.says(805, "| Unexplained receipt, or more counted than booked | It must go back | It was a sale |")
        counted = lambda time, place: event(place, "count", time, {"cash": [{"place": place, "amount": str(cr(500))}]})
        first = event("start", "open", 0, {"balances": [cash(500), line("borrowed", 600, lot="loan-1", party="vega")]})
        advice = lambda party, **about: {**event("s", "earn", 7 * DAY - 11 * HOUR, {"services": [{"as": "advice"}], "by": [{"as": "cash", "amount": str(cr(500)), "place": "purse"}]}, party=party), **about}
        for told in ([], [advice("vega", evidence=[])], [advice("stranger-1")]):
            self.close(first, counted(7 * DAY - 12 * HOUR, "treasury"), *told, counted(7 * DAY - 10 * HOUR, "purse"))
            self.assertEqual([int(self.answer("solvent")[end]) for end in ("low", "value")], [cr(500 - 600), cr(500 + 500 - 600)])

    def test_203_a_lost_ship(self):
        self.says(203, "240 − 2 × 80 = 80 cr are missing, and stay open until the notice of the loss turns up. Had nobody looked, the report would say that 240 cr were not checked.")
        first = event("start", "open", 0, {"balances": [cash(100)], "plant": [{"lot": f"ship-{name}", "item": "hauler", "place": "aurora", "amount": str(cr(80))} for name in "123"]})
        found = []
        for last in ("1", "0", None):
            seen = [fleet(7 * DAY, **{"1": "1", "2": "1", "3": last})] if last else []
            self.close(first, count("c", 7 * DAY, 100), *seen)
            found.append([int(self.answer("solvent")[end]) for end in ("low", "value", "high")])
        self.assertEqual(found[:2], [[cr(100 + 240)] * 3, [cr(100 + 160), cr(100 + 160), cr(100 + 240)]])
        self.settles("D99", found[2], [cr(100), cr(100 + 240), cr(100 + 240)])

    def test_805_two_rows_at_once(self):
        self.says(805, "At worst it is −80 cr. To add both would count the same 152 cr twice: 72 − 152 − 72 = −152 cr.")
        sold = sell("s", DAY, "crate", 10, 152, party="pilot-5", purpose="shop")
        found = []
        for row in (sold, {**sold, "evidence": []}, {**sold, "effectiveMs": None}):
            self.close(begins(1000, goods("crate", 10, 80, place="aurora")), row, count("c", 7 * DAY, 1000 + 152), purposes=[purpose("shop", "standing", "earn")])
            found.append([low for low, _ in self.both_ways("shop")[1:]])
        self.assertEqual([low for low, _ in found], [-80] * 3)
        self.assertEqual(found[0][1], -80)
        sold, back = sell("s", DAY, "plate", 4, 40, party="pilot-5", purpose="shop"), {**event("v", "void", DAY, {}, known=2 * DAY, corrects="s", revision=2), "evidence": []}
        self.close(begins(1000, goods("plate", 10, 50, place="aurora")), sold, back, count("c", 7 * DAY, 1000), purposes=[purpose("shop", "standing", "earn")], quotes=[quote("plate", "bid", 4, 10, DAY)])
        found += self.both_ways("shop")[1:]
        self.close(begins(1000), buy("a", HOUR, "water", 10, 40, purpose="shop"), buy("b", 2 * HOUR, "water", 10, 40, purpose="order-1"), sell("s", DAY, "water", 20, 120, party="pilot-5"),
                   count("c", 7 * DAY, 1040), shelf(water=0), purposes=[purpose("shop", "standing", "earn"), purpose("order-1", "order", "earn")])
        found += self.both_ways("shop")[1:]
        self.settles("E04", [found[1][1], found[2][1], *found[3:]], [-80, -80, [4 * 4 - 20, 40 - 20], [4 * 4 - 20, 40 - 20], [-40, 60 - 40], [-40, 60 - 40]])

    def test_317_half_of_it_comes_back(self):
        self.says(317, "The other 5 stay sold: 40 − 40 = 0 cr. Without friends they bring 5 × 3 = 15 cr, and 15 − 40 = −25 cr.")
        found = []
        for price in (CASH, line("receivable", 80, lot="claim-1")):
            sold = event("s", "sell", DAY, {"goods": [goods("crate", 10, 80)], "by": [price]}, place="aurora", party="pilot-5", purpose="shop")
            self.close(begins(1000, goods("crate", 10, 80, place="aurora")), sold, buy("b", 3 * DAY, "crate", 5, 40, party="pilot-5"), purposes=[purpose("shop", "standing", "earn")], quotes=[quote("crate", "bid", 3, 10, 0)])
            self.assertEqual([self.net(), self.holds("stock"), self.net("withoutFriends")], [0, cr(40), cr(15 - 40)])
            found.append([low for low, _ in self.both_ways("shop")[1:]])
        gives = event("b", "gain", 3 * DAY, {"how": "contributed", "goods": [goods("crate", 10, None)]}, place="aurora", party="pilot-5")
        self.close(begins(1000, goods("crate", 10, 80, place="aurora")), sold, gives, purposes=[purpose("shop", "standing", "earn")], quotes=[quote("crate", "bid", 3, 10, 0)])
        self.assertEqual([self.net(), self.holds("stock"), self.verdict("shop")], [0, cr(80), "quiet"])
        found.append([low for low, _ in self.both_ways("shop")[1:]])
        self.says(805, "At worst the friend never pays. Then the group gave 60 cr for its own crates, and 40 − 100 = −60 cr.")
        owed = event("s", "sell", DAY, {"goods": [goods("crate", 10, 100)], "by": [line("receivable", 100, lot="claim-1")]}, place="aurora", party="pilot-5", purpose="shop")
        self.close(begins(1000, goods("crate", 10, 80, place="aurora")), owed, buy("b", 3 * DAY, "crate", 10, 60, party="pilot-5", purpose="shop"), count("c", 7 * DAY, 940), shelf(crate=10),
                   purposes=[purpose("shop", "standing", "earn")])
        self.assertEqual(self.net(), cr(100 - 60))
        found += [[low for low, _ in self.both_ways("shop")[1:]], int(self.answer("earned")["low"]) // 100]
        self.settles("E05", found, [[15 - 40] * 2, [-80] * 2, [0] * 2, [40 - 100] * 2, 40 - 100])

    def test_805_a_friend_owes_for_what_went_back(self):
        self.says(805, "| What a related or unknown party owes the group or holds for it, as far as nothing came by the cutoff | It never comes. If it arose in what is judged, it is a loss there:")
        found = []
        for price in (60, 150):
            back = event("b", "sell", 2 * DAY, {"goods": [goods("plate", 10, price)], "by": [line("receivable", price, lot="claim-1")]}, place="aurora", party="pilot-5", purpose="shop")
            self.close(begins(1000), buy("a", DAY, "plate", 10, 100, party="pilot-5", purpose="shop"), back, count("c", 7 * DAY, 900), shelf(plate=0), purposes=[purpose("shop", "standing", "earn")])
            found.append([*self.both_ways("shop")[1:], self.both_ends("earned")])
        self.assertEqual([flows for flows, *_ in found], [[-100, 60 - 100], [-100, 150 - 100]])
        self.settles("E51", found, [[[-100, -40]] * 3, [[-100, 50]] * 3])

    def test_805_one_claim_and_two_purposes(self):
        self.says(805, "The books show 50 − 40 = +10 cr for the shop and 50 − 30 = +20 cr for the order.", "so the shop loses all of it, as it would if somebody gave it up ([607] (5)): 10 − 100 = −90 cr.")
        owed = event("s", "sell", DAY, {"goods": [goods("crate", 10, 100)], "by": [line("receivable", 100, lot="claim-1")]}, place="aurora", party="pilot-5", purpose="shop")
        self.close(begins(1000, goods("crate", 10, 80, place="aurora")), owed, buy("b", 3 * DAY, "crate", 5, 30, party="pilot-5", purpose="order-1"), count("c", 7 * DAY, 970), shelf(crate=5),
                   purposes=[purpose("shop", "standing", "earn"), purpose("order-1", "order", "earn")], quotes=[quote("crate", side, 10, 100, time) for side in ("bid", "ask") for time in (DAY, 3 * DAY, 7 * DAY)])
        self.assertEqual([self.net(), self.both_ends("earned")], [cr(10 + 20), [30 - 100, 30]])
        self.settles("E46", [self.both_ways("shop")[1:], self.both_ways("order-1")[1:]], [([-90, 10], [-90, 10]), ([0, 20], [0, 20])])

    def test_805_a_friend_s_price_without_a_purpose(self):
        bought, works, found = buy("b", HOUR, "water", 20, 80, purpose="shop"), [purpose("shop", "standing", "earn"), purpose("order-1", "order", "earn")], []
        for bids in ([], [quote("water", "bid", 9, 10, 2 * DAY)]):
            self.close(begins(1000), bought, spend("u", DAY, "upkeep", 10, purpose="shop"), sell("s", 2 * DAY, "water", 10, 60, party="pilot-5"), count("c", 7 * DAY, 970), shelf(water=10), purposes=works, quotes=bids)
            found.append(self.both_ways("shop")[1:])
        self.assertEqual(found.pop(0), ([-40 - 10, 60 - 40 - 10],) * 2)
        flows, closing = found[0]
        self.assertEqual(closing, [-10, 60 - 40 - 10])
        self.settles("E19", flows, closing)

    def test_403_one_offer_for_two_deals(self):
        self.says(403, "For the second ten nobody else had any, so what the friend gave with them is unknown.")
        bought = [buy(f"b{hour}", hour * HOUR, "plate", 10, amount, party="pilot-5", purpose="shop") for hour, amount in ((25, 50), (39, 60))]
        found = []
        for depth in (20, 10):
            self.close(begins(1000), *bought, sell("s", 3 * DAY, "plate", 20, 180, purpose="shop"), purposes=[purpose("shop", "standing", "earn")], quotes=[quote("plate", "ask", 7, depth, 2 * DAY)])
            found.append([self.answer("pays:purpose:shop")["low"], next(row for row in self.flows["purposes"] if row["id"] == "shop")["range"]["low"]])
        self.assertEqual(found.pop(0), [str(cr(180 - 2 * 70))] * 2)
        self.assertEqual(found[0][0], None)
        self.settles("E08", found[0][1], None)

    def test_607_units_from_two_origins(self):
        came = [event(f"g{hour}", "gain", hour * HOUR, {"how": "mined", "goods": [goods("ore", units, None)]}, place="aurora", purpose=work) for hour, units, work in ((1, 30, "shop"), (2, 10, "mine"))]
        self.close(begins(1000), *came, use("u", DAY, "ore", 14, "supplies", purpose="shop"), earn("e", 2 * DAY, 400, purpose="shop"), shelf(ore=26),
                   purposes=[purpose("shop", "standing", "earn"), purpose("mine", "standing", "make", ore=10)], quotes=[quote("ore", "ask", 7, 1000, 7 * DAY)])
        shop = next(row for row in self.flows["purposes"] if row["id"] == "shop")
        self.assertEqual(int(self.answer("pays:purpose:shop")["low"]), cr(400 - 14 * 7))
        self.settles("E06", [int(shop["range"]["low"]), sorted(int(row["amount"]) for row in shop["unpriced"])], [cr(400 - 14 * 7), [3, 11]])

    def test_607_a_friend_s_goods_come_back_for_another(self):
        cheap = buy("f", HOUR, "water", 20, 40, party="pilot-5", purpose="order-1")
        self.close(begins(1000), cheap, sell("s", DAY, "water", 3, 6), buy("b", 2 * DAY, "water", 2, 18, party="vega", purpose="shop"),
                   purposes=[purpose("shop", "standing", "earn"), purpose("order-1", "order", "earn")], quotes=[quote("water", "ask", 6, 50, HOUR)])
        shop = next(row for row in self.flows["purposes"] if row["id"] == "shop")
        self.assertEqual([int(shop["result"]), int(shop["range"]["low"])], [cr(2 * 2 - 18)] * 2)
        said = self.answer("pays:purpose:shop")
        self.settles("E07", [int(said["low"]), int(said["value"])], [cr(2 * 2 - 18)] * 2)

    def test_303_for_nothing(self):
        self.says(303, "What came for a price of zero is a gift, and unpriced as well.", "With water at 6 cr it is 60 − 5 × 6 = +30 cr ([805]).")
        found = []
        for amount in (None, 0):
            gift = event("g", "buy", HOUR, {"goods": [goods("water", 10, amount)]}, place="aurora", party="vega", purpose="shop")
            self.close(begins(1000), gift, buy("b", 2 * HOUR, "water", 10, 80, purpose="shop"), sell("s", DAY, "water", 10, 100, purpose="shop"), shelf(water=10),
                       purposes=[purpose("shop", "standing", "earn")], quotes=[quote("water", "ask", 6, 50, 7 * DAY)])
            found.append([self.earned("cost-of-sales"), [row["amount"] for row in self.notes("unpriced", side="used")], *self.both_ways("shop")[1:]])
        want = [cr(40), ["5"], [30, 60], [30, 60]]
        self.assertEqual(found.pop(0), want)
        self.settles("E09", found[0], want)

    def test_805_stock_that_nobody_counted(self):
        self.says(805, "At worst they are gone, and the shop had bought them: 20 − 80 = −60 cr. The verdict is `unknown` until somebody counts.")
        works, week = [purpose("shop", "standing", "earn")], [begins(1000), buy("b", HOUR, "plate", 20, 160, purpose="shop"), sell("s", DAY, "plate", 10, 100, purpose="shop"), count("c", 7 * DAY, 940)]
        found = []
        for told, bid in ((shelf(plate=10), 9), (None, 9), (shelf(plate=10), 4)):
            self.close(*week, *([told] if told else []), purposes=works, quotes=[quote("plate", "bid", bid, 50, 7 * DAY)])
            found.append(self.both_ways("shop"))
        self.assertEqual(found.pop(0), ("pays", [20, 20], [20, 20]))
        self.settles("E12", found, [("unknown", [-60, 20], [-60, 20]), ("unknown", [-20, 20], [-20, 20])])

    def test_805_what_to_find_out_first(self):
        self.says(805, "| 2. The receipt of a guest who paid 25 cr turns up | 25 | −10 + 25 = +15. The shop `pays` |", "| 3. What were 5 cr of fuel for? | 5 | Nobody needs to know |")
        guest, found = earn("g", 2 * DAY, 25, purpose="shop"), []
        for counted, shown in ((False, False), (True, False), (True, True)):
            self.close(begins(1000, goods("fuel", 10, 5, place="aurora")), buy("b", DAY, "plate", 10, 60, party="kestrel", purpose="shop"), earn("h", DAY, 10, purpose="shop"), guest if shown else {**guest, "evidence": []},
                       spend("u", 2 * DAY, "upkeep", 15, party="kestrel", purpose="shop", actor="pilot-1"), use("f", 3 * DAY, "fuel", 10, "fuel", actor="pilot-1"), count("c", 7 * DAY, 960),
                       *([shelf(plate=10, fuel=0)] if counted else []), purposes=[purpose("shop", "standing", "earn")])
            told = self.answer("pays:purpose:shop")
            items = [(-int(shift["low"]), bool(row["needs"])) for row in self.statement["doubts"] for shift in row["shifts"] if shift["verdict"] == told["id"]]
            found.append([told["value"], told["low"], told["firm"], sorted(items, reverse=True)])
        self.assertEqual(found, [[str(cr(20)), str(cr(-70)), False, [(cr(60), True), (cr(25), True), (cr(5), True)]], [str(cr(20)), str(cr(-10)), False, [(cr(25), True), (cr(5), True)]],
                                 [str(cr(20)), str(cr(15)), True, [(cr(5), True)]]])

    def test_805_lost_without_a_price(self):
        self.says(805, "| Unpriced units that were used, sold or lost, or are missing | They cost the independent ask of what came in without a price.")
        mined = event("g", "gain", HOUR, {"how": "mined", "goods": [goods("water", 10, None)]}, place="aurora", purpose="shop")
        raid = event("x", "lose", DAY, {"cause": "raid", "goods": [goods("water", 5)]}, place="aurora")
        found = []
        for cashed, *rest in ((20, shelf(water=5)), (20, raid, shelf(water=5)), (70, sell("n", DAY, "water", 10, 50), shelf(water=0))):
            self.close(begins(1000), mined, earn("s", 2 * HOUR, 20, party="vega", purpose="shop"), *rest, count("c", 7 * DAY, 1000 + cashed),
                       purposes=[purpose("shop", "standing", "earn")], quotes=[quote("water", "ask", 6, 50, 7 * DAY)])
            found.append(self.both_ways("shop"))
        self.assertEqual([(verdict, flow) for verdict, flow, _ in found], [("unknown", [-10, 20]), ("unknown", [-10, 20]), ("pays", [10, 70])])
        self.settles("E15", [close for _, _, close in found], [[-10, 20], [-10, 20], [10, 70]])

    def test_805_a_purchase_that_nobody_can_show(self):
        self.says(805, "At worst that purchase did not happen, and they cost 100 cr: 50 − 100 = −50 cr. The verdict of the shop is `unknown`.")
        self.says(805, "If they were there before the sale, ten plates cost 10 × 110 ÷ 20 = 55 cr, and 50 − 55 = −5 cr.")
        works, plates = [purpose("shop", "standing", "earn"), purpose("order-1", "order", "earn")], goods("plate", 10, 100, place="aurora")
        found = []
        for shown in (["receipt-b"], []):
            bought = {**buy("b", DAY, "plate", 90, 9, purpose="order-1"), "evidence": shown}
            self.close(begins(1000, plates), bought, sell("s", 2 * DAY, "plate", 10, 50, purpose="shop"), count("c", 7 * DAY, 1041), shelf(plate=90), purposes=works)
            found.append(self.both_ways("shop"))
        gone = {**sell("x", HOUR, "plate", 10, 100, purpose="order-1"), "evidence": []}
        self.close(begins(1000, plates), gone, buy("b", DAY, "plate", 10, 10, purpose="shop"), sell("s", 2 * DAY, "plate", 10, 30, purpose="shop"), count("c", 7 * DAY, 1120), shelf(plate=10), purposes=works)
        found.append(self.both_ways("shop"))
        undated = {**buy("b", DAY, "plate", 10, 100, purpose="order-1"), "effectiveMs": None}
        self.close(begins(1000, goods("plate", 10, 10, place="aurora")), undated, sell("s", 3 * DAY, "plate", 10, 50, purpose="shop"), count("c", 7 * DAY, 950), shelf(plate=10), purposes=works)
        found.append(self.both_ways("shop"))
        self.says(805, "Work it out again as the third table says: without the entry if at its worst it did not happen, and in each case of (10) if its time is missing.")
        told = buy("b", DAY, "plate", 10, 10, purpose="order-1")
        again = {**buy("b2", DAY + 60_000, "plate", 10, 10, purpose="order-1"), "evidence": told["evidence"]}
        self.close(begins(1000, plates), told, again, sell("s", 2 * DAY, "plate", 10, 50, purpose="shop"), count("c", 7 * DAY, 1030), shelf(plate=20), purposes=works)
        found.append(self.both_ways("shop"))
        self.says(805, "That undoes the sale, and 50 − 55 = −5 cr is left. If the purchase did not happen, the sale stands, and so do the 30 cr. The verdict is `unknown`.")
        first, gift = buy("b", HOUR, "water", 15, 60, purpose="shop"), use("a", DAY, "water", 5, "aid", party="vega", purpose="shop")
        for gone, paid, cashed in ((sell("s", DAY, "water", 5, 50, purpose="shop"), 55, 935), (gift, 25, 915)):
            back = {**buy("r", 2 * DAY, "water", 5, paid, party="vega", purpose="shop"), "evidence": []}
            self.close(begins(1000), first, gone, back, count("c", 7 * DAY, cashed), shelf(water=15), purposes=works)
            found.append(self.both_ways("shop"))
        self.assertEqual(found.pop(0), ("pays", [39, 39], [39, 39]))
        sold = {**sell("s", DAY, "crate", 10, 100, purpose="shop"), "evidence": []}
        self.close(begins(1000, goods("crate", 10, 80, place="aurora")), sold, buy("b", 3 * DAY, "crate", 10, 60, party="vega", purpose="shop"), count("c", 7 * DAY, 1040), shelf(crate=20), purposes=works)
        found.append(self.both_ways("shop"))
        found += [closing for closing, _ in self.two_weeks_of_an_order()] + [self.two_halves()[2], *(closing for _, _, closing in self.typed_sales(1, 2))]
        self.settles("E10", found, [("unknown", [-50, 39], [-50, 39]), ("unknown", [-25, 20], [-25, 20]), ("unknown", [-5, 40], [-5, 40]), ("unknown", [-5, 10], [-5, 10]),
                                    ("unknown", [-5, 30], [-5, 30]), ("costs", [-25, -20], [-25, -20]), ("unknown", [0, 40], [0, 40]), [-5, 40], [-5, 40], [-50, 39], [-50, 120], [-50, 120]])

    def typed_sales(self, *numbers):
        found, works = [], [purpose("shop", "standing", "earn"), purpose("watch", "standing", "defend", days=7)]
        real = [sell("s", 3 * DAY, "crate", 10, 200, party="kestrel", purpose="shop"), buy("b", 5 * DAY, "crate", 10, 250, party="kestrel", purpose="shop")]
        for number in numbers:
            typed = [{**sell(f"t{day}", day * DAY, "crate", 10, 250, party="kestrel", purpose="watch"), "evidence": []} for day in range(1, number + 1)]
            self.close(begins(1000, goods("crate", 40, 320, place="aurora")), *typed, *real, count("c", 7 * DAY, 950 + 250 * number), shelf(crate=40 - 10 * number), purposes=works)
            found.append(self.both_ways("shop"))
        return found

    def test_805_a_typed_sale_in_front_of_a_real_one(self):
        self.says(805, "Without the typed sale the real one is undone, and 200 − 250 = −50 cr. The count then misses ten crates, but no purpose had brought them in. The verdict is `unknown`.", "They stand, or are matched with the next deal that fits, if there is one",
                  "start from the books with every open entry in them, one without a time at its first moment, and from the books with none.")
        none, *typed = self.typed_sales(0, 1, 2)
        self.assertEqual(none, ("costs", [-50, -50], [-50, -50]))
        self.settles("E23", [flows for _, flows, _ in typed], [[-50, 120]] * 2)

    def test_805_a_typed_purchase_in_front_of_a_real_sale(self):
        self.says(805, "Without the typed purchase the shop sold plates of its own: 90 − 100 = −10 cr. The verdict is `unknown`.", "The deals, gifts and support that it undoes or that undo it ([317] (6), [312] (4))")
        found = []
        for typed in ([], [{**buy("b", DAY, "plate", 10, 10, party="vega", purpose="shop"), "evidence": []}]):
            self.close(begins(1000, goods("plate", 10, 100, place="aurora")), *typed, sell("s", 2 * DAY, "plate", 10, 90, purpose="shop"),
                       count("c", 7 * DAY, 1090 - 10 * len(typed)), shelf(plate=10 * len(typed)), purposes=[purpose("shop", "standing", "earn")])
            found.append(self.both_ways("shop"))
        self.assertEqual(found[0], ("costs", [-10, -10], [-10, -10]))
        self.settles("E47", found[1], ("unknown", [-10, 80], [-10, 80]))

    def test_805_a_purchase_without_a_time_that_goes_back(self):
        self.says(805, "The deals, gifts and support that it undoes or that undo it ([317] (6), [312] (4))", "The claims and debts that it pays | They are open again", "Work it out again as the third table says: without the entry if at its worst it did not happen, and in each case of (10) if its time is missing.")
        found, bought = [], {**buy("b", DAY, "plate", 10, 10, party="vega", purpose="shop"), "effectiveMs": None}
        given = event("g", "use", 2 * DAY, {"goods": [goods("plate", 10)], "from": {"place": "aurora"}, "into": [{"as": "aid"}]}, place="aurora", party="vega", purpose="shop")
        for leaves, price in ((sell("s", 2 * DAY, "plate", 10, 90, purpose="shop"), 90), (given, 0)):
            self.close(begins(1000, goods("plate", 10, 100, place="aurora")), earn("e", HOUR, 50, purpose="shop"), bought, leaves,
                       count("c", 7 * DAY, 1000 + 50 - 10 + price), shelf(plate=10), purposes=[purpose("shop", "standing", "earn")])
            found.append(self.both_ways("shop"))
        self.settles("E57", found, [("pays", [50 + 90 - 100, 50 + 90 - 10], [50 + 90 - 100, 50 + 90 - 10]), ("unknown", [50 - 100, 50 - 10], [50 - 100, 50 - 10])])

    def two_halves(self):
        typed = [{**buy(f"b{number}", DAY + number * HOUR, "plate", 45, "4.50", purpose="order-1"), "evidence": []} for number in range(2)]
        self.close(begins(1000, goods("plate", 10, 100, place="aurora")), *typed, sell("s", 2 * DAY, "plate", 10, 50, purpose="shop"), count("c", 7 * DAY, 1041), shelf(plate=90),
                   purposes=[purpose("shop", "standing", "earn"), purpose("order-1", "order", "earn")])
        return self.both_ways("shop")

    def test_805_a_purchase_in_two_halves(self):
        self.says(805, "That is less than 39.10, so the first round leaves both out, and 50 − 100 = −50 cr.", "Whoever adds up what each half changes gets 39.10 − 2 × 8.10 = +22.90 cr, and calls it certain.")
        favor, sale = buy("f", DAY, "water", 10, 10, party="pilot-5", purpose="shop"), sell("s", 3 * DAY, "water", 10, 50, purpose="shop")
        halves = self.two_halves()[:2]
        self.close(begins(1000), favor, {**sale, "evidence": []}, count("c", 7 * DAY, 1040), shelf(water=10), purposes=[purpose("shop", "standing", "earn")], quotes=[quote("water", "ask", 6, 50, DAY)])
        beside = self.both_ways("shop")[:2]
        dear = buy("f", DAY, "water", 10, 100, party="kestrel", purpose="shop")
        self.close(begins(1000), dear, {**sale, "effectiveMs": None}, count("c", 7 * DAY, 900), shelf(water=10), purposes=[purpose("shop", "standing", "earn")], quotes=[quote("water", "bid", 4, 50, 7 * DAY)])
        self.settles("E22", [halves, beside, self.both_ways("shop")[2]], [("unknown", [-50, 39]), ("unknown", [-10, 40]), [-60, 0]])

    def test_805_a_search_that_stops_early(self):
        self.says(805, "So it names the 30 entries that it left out. It knows no end for them, and the verdict is `unknown`.")
        parts = 1490
        typed = [{**buy(f"b{number:04}", DAY + number * 10_000, "plate", 1, "0.10", purpose="order-1"), "evidence": []} for number in range(parts)]
        self.close(begins(1000, goods("plate", 10, 100, place="aurora")), *typed, sell("s", 3 * DAY, "plate", 10, 50, purpose="shop"), purposes=[purpose("shop", "standing", "earn"), purpose("order-1", "order", "earn")])
        verdict, *ends = self.both_ways("shop")
        self.assertTrue(all(high is None or high >= 50 - 2 for _, high in ends), ends)
        flow, close = [low is None or low <= 50 - 100 for low, _ in ends]
        self.assertEqual([close, self.answer("pays:purpose:shop")["firm"]], [True, False])
        self.settles("E40", [verdict, flow], ["unknown", True])

    def lost_with_others(self, stock, *rows, earned):
        self.close(begins(1000, *stock), *rows, earn("e", 5 * DAY, earned, purpose="shop"), shelf(plate=30), purposes=[purpose(name, "standing", "earn") for name in ("shop", "mine")])
        return [self.both_ways(name)[1:] for name in ("shop", "mine")]

    def test_805_whose_plates_were_lost(self):
        self.says(805, "Whose goods a loss took ([607] (5)) | It is shared again over what was there", "Without that purchase all of them were the shop's: 200 − 300 = −100 cr.")
        theirs = {**buy("m", 2 * DAY, "plate", 30, 300, purpose="mine"), "evidence": []}
        raid = event("x", "lose", 3 * DAY, {"cause": "raid", "goods": [goods("plate", 30)]}, place="aurora")
        found = self.lost_with_others([], buy("b", DAY, "plate", 30, 300, purpose="shop"), theirs, raid, earned=200)
        right = [[200 - 300, 200 - 300 // 2], [-300 // 2, 0]]
        self.assertEqual([close for _, close in found], right)
        self.settles("E66", [flow for flow, _ in found], right)

    def test_805_a_loss_after_goods_went_back(self):
        self.says(805, "Whose goods a loss took ([607] (5)) | It is shared again over what was there", "If the purchase did not happen, the sale stands")
        bought, raid = {**buy("b", DAY, "plate", 30, 300, party="vega", purpose="shop"), "evidence": []}, event("x", "lose", 3 * DAY, {"cause": "raid", "goods": [goods("plate", 10)]}, place="aurora")
        found = self.lost_with_others([goods("plate", 30, 300, place="aurora")], bought, sell("s", 2 * DAY, "plate", 20, 200, purpose="shop"), raid, earned=100)
        self.settles("E67", found[0][1], [100 - 100 * 10 // 40, 100])

    def test_805_support_that_went_back(self):
        self.says(805, "So 50 cr of the support went back and were a loan ([312] (4)): 5 + 60 − 50 − 40 = −25 cr.", "all of the support stands, and the shop shows 5 + 60 − 40 = +25 cr.")
        support = event("p", "collect", 3 * DAY, {"from": [line("support", 60)], "to": [cash(60)]}, party="vega", purpose="shop")
        rows = [spend("k", DAY, "upkeep", 40, purpose="shop"), earn("e", DAY + HOUR, 5, party="kestrel", purpose="shop"), support, buy("b", 2 * DAY, "water", 10, 50, party="vega", purpose="mine"),
                {**sell("s", 3 * DAY, "water", 10, 50, party="vega", purpose="mine"), "evidence": []}, use("g", 4 * DAY, "water", 10, "aid", party="vega", purpose="mine")]
        ends = []
        for told in (rows, [row for row in rows if row["id"] != "s"]):
            self.close(begins(1000, goods("water", 10, 30, place="aurora")), *told, shelf(water=10 * (told is not rows)), purposes=[purpose(name, "standing", "earn") for name in ("shop", "mine")])
            ends.append([[*self.both_ways(name)[1:]] for name in ("shop", "mine")])
        self.assertEqual(ends[1], [[[-25, -25], [-25, -25]], [[0, 0], [0, 0]]])
        self.settles("E68", ends[0], [[[-25, 25], [-25, 25]], [[-30, 0], [-30, 0]]])

    def test_805_an_undated_deal_that_comes_back(self):
        self.says(805, "The deals, gifts and support that it undoes or that undo it ([317] (6), [312] (4))", "The claims and debts that it pays | They are open again", "Work it out again as the third table says: without the entry if at its worst it did not happen, and in each case of (10) if its time is missing.")
        seen = lambda row, day: {**row, "effectiveMs": None, "observedMs": str(day * DAY), "admittedMs": str(day * DAY)}
        sale, gift = sell("s", DAY, "crate", 10, 200, party="kestrel", purpose="shop"), use("g", DAY, "crate", 10, "aid", party="kestrel", purpose="shop")
        back = lambda paid: buy("b", 3 * DAY, "crate", 10, paid, party="kestrel", purpose="shop")
        found = []
        for rows, left in (((seen(sale, 1), back(150)), 50), ((seen(gift, 1), back(60)), 50), ((sale, seen(back(150), 6)), 30)):
            self.close(begins(1000, goods("crate", 40, 320, place="aurora")), *rows, shelf(crate=left), purposes=[purpose("shop", "standing", "earn")])
            found.append(self.both_ways("shop")[1:])
        right = [[0, 200 - 150], [-60, 0], [200 - 150, 200 - 80]]
        self.assertEqual([close for _, close in found], right)
        self.settles("E41", [flow for flow, _ in found], right)

    def test_805_two_deals_without_a_time(self):
        self.says(805, "So it is enough to leave the entry out, and to try one moment between each two of these.",
                  "start from the books with every open entry in them, one without a time at its first moment, and from the books with none.")
        seen = lambda row: {**row, "effectiveMs": None, "observedMs": str(6 * DAY), "admittedMs": str(6 * DAY)}
        deals = [seen(sell("s", DAY, "crate", 10, 200, party="kestrel", purpose="shop")), seen(buy("b", 3 * DAY, "crate", 10, 250, party="kestrel", purpose="mine"))]
        self.close(begins(1000, goods("crate", 40, 320, place="aurora")), *deals, shelf(crate=40), purposes=[purpose(name, "standing", "earn") for name in ("shop", "mine")])
        self.settles("E44", self.both_ways("mine")[2], [200 - 250, 0])

    def test_805_two_that_only_hurt_together(self):
        self.says(805, "In each round try every item alone and every two together.", "The 10 that it sold cost 10 × 120 ÷ 20 = 60 cr, and 10 + 40 − 60 = −10 cr. Every other case gives +10 cr or more.")
        undated = lambda row: {**row, "effectiveMs": None, "observedMs": str(6 * DAY), "admittedMs": str(6 * DAY)}
        deals = [buy("b", 3 * DAY, "water", 10, 110, purpose="shop"), sell("s", 4 * DAY, "water", 10, 40, purpose="shop")]
        works, found = [purpose("shop", "standing", "earn"), purpose("mine", "standing", "make", water=10)], []
        for told in (deals, [undated(row) for row in deals], [undated(row) for row in reversed(deals)]):
            self.close(begins(1000, goods("water", 90, 90, place="aurora")), earn("e", HOUR, 10, purpose="shop"), use("u", 2 * DAY, "water", 80, "supplies", purpose="mine"), *told, shelf(water=10), purposes=works)
            found.append(self.both_ways("shop")[1:])
        self.assertEqual(found.pop(0), ([-10, -10],) * 2)
        self.settles("E52", found, [([-10, 40],) * 2] * 2)

    def test_805_what_changes_between_two_entries(self):
        self.says(805, "at an entry in its pools or with its party, where a limit in days begins or ends ([318]), and where another price or another kind of party counts ([403], [101])", "If it was later, the plates went back to Vega ([317] (6)), and 200 − 210 = −10 cr.")
        at = lambda row, day, seen: {**row, "effectiveMs": day and str(day * DAY), "observedMs": str(seen * DAY), "admittedMs": str(seen * DAY)}
        shop, bought, sold = [purpose("shop", "standing", "earn")], buy("b", 0, "plate", 10, 210, party="vega", purpose="shop"), sell("s", 12 * DAY, "plate", 10, 200, purpose="shop")
        bids, friend = [quote("crate", "bid", 12, 10, DAY), quote("crate", "bid", 3, 10, 6 * DAY)], sell("f", 0, "crate", 10, 100, party="pilot-5", purpose="shop")
        limits, prices = [], []
        for day in (4, 5, None):
            self.close(begins(1000, goods("plate", 10, 100, place="aurora")), at(bought, day, day or 11), sold, shelf(14 * DAY, plate=10), days=14, purposes=shop)
            limits.append(self.both_ways("shop")[1:])
        for day in (1, 3, 6, None):
            self.close(begins(1000, goods("crate", 10, 80, place="aurora")), at(friend, day, day or 7), quotes=bids, purposes=shop)
            prices.append(self.both_ways("shop")[1:])
        self.assertEqual(limits[:2], [([200 - 155] * 2,) * 2, ([200 - 210] * 2,) * 2])
        self.assertEqual(prices[:3], [([100 - 80] * 2,) * 2, ([-80, 100 - 80],) * 2, ([30 - 80, 100 - 80],) * 2])
        self.settles("E53", [limits[2], prices[3]], [([-10, 100],) * 2, ([-80, 20],) * 2])

    def two_weeks_of_an_order(self):
        week, works, found = 7 * DAY, [purpose("order-1", "order", "earn"), purpose("mine", "standing", "make", plate=10)], []
        undated = {**buy("b", 8 * DAY, "plate", 10, 100, purpose="mine"), "effectiveMs": None}
        sales = [sell(f"s{day}", day * DAY, "plate", 5, 25, purpose="order-1") for day in (3, 10)]
        for start in (week, 0):
            self.close(begins(1000, goods("plate", 10, 10, place="aurora")), *sales, undated, count("c", 2 * week, 950), shelf(2 * week, plate=10), purposes=works,
                       period={"fromMs": str(start), "toMs": str(2 * week), "knownByMs": str(2 * week + DAY)})
            row = next(row for row in self.flows["purposes"] if row["id"] == "order-1")
            judged = (row["toDate"] or row)["range"]
            found.append((self.both_ways("order-1")[2], (row["verdict"], [int(judged[end]) // 100 for end in ("low", "high")])))
        return found

    def test_805_no_time_in_an_order_of_two_weeks(self):
        self.says(805, "For an order that start is its beginning, not that of the period ([607] (8)), but never before the books began ([202]).",
                  "An order that sells five of them last week and five this week gets the same two answers, in the report of this week and in one over both weeks.")
        last, both = [flows for _, flows in self.two_weeks_of_an_order()]
        self.assertEqual(both, ("unknown", [-5, 40]))
        self.settles("E18", last, both)

    def test_805_no_time_in_an_order_older_than_the_books(self):
        self.says(202, "Everything up to and<br/>including the start<br/>= opening")
        first, second = {**sell("a", DAY, "water", 3, 27, purpose="order-1"), "effectiveMs": None}, sell("b", 4 * DAY, "water", 1, 4, party="kestrel", purpose="order-1")
        found = []
        for approved in (HOUR, 0):
            work = purpose("order-1", "order", "earn")
            work["revisions"] = [{**row, "effectiveMs": str(approved), "admittedMs": str(approved)} for row in work["revisions"]]
            self.close(begins(1000, goods("water", 5, 40, place="aurora")), first, second, shelf(water=1), purposes=[work])
            found.append((*self.both_ways("order-1"), self.answer("pays:purpose:order-1")["firm"]))
        self.assertEqual([found[0], found[1][:2]], [("costs", [-4, -1], [-4, -1], True), ("costs", [-4, -1])])
        self.settles("E55", found[1], found[0])

    def test_302_an_order_that_is_gone(self):
        self.says(302, "If nobody looks at it, these 900 cr were not checked, and at worst 1,000 − 900 = 100 cr are left ([805]).")
        posted = event("o", "begin", DAY, {"as": "bid", "cash": [{"place": "treasury", "amount": str(cr(900))}]}, lot="order-7", place="aurora", purpose="shop")
        seen = lambda *held: event("c", "count", 7 * DAY, {"cash": [{"place": "treasury", "amount": str(cr(100 + 20))}, *({"lot": "order-7", "amount": str(cr(amount))} for amount in held)]})
        found = []
        for look in (seen(900), seen()):
            self.close(begins(1000), posted, earn("g", 2 * DAY, 20, party="kestrel", purpose="shop"), look, purposes=[purpose("shop", "standing", "earn")])
            found.append([self.both_ends("solvent"), *self.both_ways("shop")[1:]])
        self.assertEqual(found.pop(0), [[1020, 1020], [20, 20], [20, 20]])
        self.assertEqual(found[0], [[1020 - 900, 1020], [20 - 900, 20], [20 - 900, 20]])

    def test_203_a_job_that_is_gone(self):
        self.says(203, "So what the game's list no longer shows as still to come is missing, and if it does not show the job, all of it.", "40 + 3 = 43 cr are missing.")
        start = event("j", "begin", DAY, {"as": "job", "goods": [goods("ore", 10)], "from": {"place": "foundry"}, "makes": [goods("plate", 5)]}, lot="job-1", place="foundry", purpose="shop")
        rows = [begins(1000, goods("ore", 10, 40, place="foundry")), start, event("u", "use", DAY, {"goods": [goods("ore", 10)], "from": {"lot": "job-1"}}, lot="job-1", purpose="shop"),
                event("f", "spend", DAY, {"by": [cash(3)], "into": [{"to": "job-1", "as": "fee"}]}, purpose="shop"), count("c", 7 * DAY, 997)]
        there, gone = [], []
        for asks in ([], [quote("ore", "ask", 5, 100, 7 * DAY, "foundry")]):
            for found, plates in ((there, 5), (gone, 0)):
                self.close(*rows, inside("job-1", "plate", plates), purposes=[purpose("shop", "standing", "earn")], quotes=asks)
                found.append([self.holds("work-in-progress"), self.holds("unidentified"), self.net(), self.both_ends("earned"), *self.both_ways("shop")[1:]])
        self.assertEqual(there, [[cr(43), 0, 0, [0, 0], [0, 0], [0, 0]]] * 2)
        self.assertEqual([row[:3] for row in gone], [[0, -cr(43), 0]] * 2)
        self.assertEqual([row[3:] for row in gone], [[[-43, 0]] * 3] * 2)

    def test_203_a_job_that_waits(self):
        self.says(203, "Count a job by what it still has to give. The goods in it and what it has cost go with that, in the same share ([403.1] (8)).", "Had the list shown the job with five plates to come, nothing would be open, whether it runs or still waits.")
        start = event("j", "begin", DAY, {"as": "job", "goods": [goods("ore", 10)], "from": {"place": "foundry"}, "makes": [goods("plate", 5)]}, lot="job-1", place="foundry", purpose="shop")
        fee = event("f", "spend", DAY, {"by": [cash(3)], "into": [{"to": "job-1", "as": "fee"}]}, purpose="shop")
        rows, found = [begins(1000, goods("ore", 10, 40, place="foundry")), start, fee, count("c", 7 * DAY, 997)], []
        for looks in ([inside("job-1", "plate", 5)], []):
            self.close(*rows, *looks, purposes=[purpose("shop", "standing", "earn")], quotes=[quote("ore", "bid", 4, 100, 7 * DAY, "foundry"), quote("plate", "bid", 12, 100, 7 * DAY, "foundry")])
            found.append([self.both_ends("earned"), self.both_ends("solvent")])
        self.assertEqual(found.pop(), [[-43, 0], [997, 1040]])
        self.settles("E79", found, [[[0, 0], [1040, 1040]]])

    def test_203_a_part_of_a_job(self):
        self.says(203, "With two to come, 43 × 3 ÷ 5 = 25.80 cr would be missing until somebody finds the other three plates.")
        found = []
        for ore, spent, plates, left in ((40, 3, 5, 2), (1000, 0, 100, 80)):
            put_in = goods("ore", 10, ore, place="foundry")
            start = event("j", "begin", DAY, {"as": "job", "goods": [goods("ore", 10)], "from": {"place": "foundry"}, "makes": [goods("plate", plates)]}, lot="job-1", place="foundry", purpose="shop")
            fee = [event("f", "spend", DAY, {"by": [cash(spent)], "into": [{"to": "job-1", "as": "fee"}]}, purpose="shop")] * bool(spent)
            run = event("u", "use", DAY, {"goods": [goods("ore", 10)], "from": {"lot": "job-1"}}, lot="job-1", purpose="shop")
            self.close(begins(1000, put_in), start, *fee, run, count("c", 7 * DAY, 1000 - spent), inside("job-1", "plate", left), purposes=[purpose("shop", "standing", "earn")],
                       quotes=[quote("plate", "bid", 30, 500, 7 * DAY, "foundry")])
            found.append([self.holds("work-in-progress"), self.holds("unidentified"), self.answer("earned")["low"], self.answer("earned")["high"]])
        self.settles("E80", found, [[cr(43) - 2580, -2580, "-2580", "0"], [cr(800), -cr(200), str(-cr(200)), "0"]])

    def test_203_what_is_fitted_to_a_ship(self):
        self.says(203, "Count money and goods by amount, wherever they are: on a shelf, in a hold, fitted to a ship,")
        ship = event("b", "buy", HOUR, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": str(cr(300))}], "by": [CASH]}, place="aurora", party="kestrel")
        fitted = event("f", "move", 3 * HOUR, {"goods": [goods("laser", 4)], "to": {"lot": "ship-1"}}, place="aurora")
        found = []
        for lasers in ([goods("laser", 4, lot="ship-1")], [goods("laser", 1, lot="ship-1")], []):
            looks = event("fleet", "count", 7 * DAY, {"goods": [goods("hauler", 1, lot="ship-1"), *lasers]}, place="aurora")
            self.close(begins(1000), ship, buy("l", 2 * HOUR, "laser", 4, 400), fitted, looks, count("c", 7 * DAY, 300), shelf(laser=0))
            found.append(self.both_ends("solvent"))
        self.assertEqual(found, [[1000, 1000], [1000 - 400 * 3 // 4, 1000], [1000 - 400, 1000]])

    def test_203_gone_on_the_way(self):
        self.says(203, "Count money and goods by amount, wherever they are: on a shelf, in a hold, fitted to a ship, set aside, in a job, on their way or with others ([302] (8)).",
                  "So 100 × 8 ÷ 10 = 80 cr were not checked, and at worst 100 − 80 = 20 cr are left ([805]).")
        seen, unseen = [], []
        for kind, more in (("run", {}), ("parcel", {"party": "kestrel"}), ("ask", {}), ("job", {})):
            leaves = event("o", "begin", 5 * DAY, {"as": kind, "goods": [goods("plate", 8)], "from": {"place": "aurora"}, "makes": [goods("lamp", 1)] * (kind == "job")}, lot="lot-7", place="aurora", **more)
            for found, looks in ((seen, [inside("lot-7", "plate", 8)]), (unseen, [])):
                self.close(begins(1000, goods("plate", 10, 100, place="aurora")), leaves, count("c", 7 * DAY, 1000), shelf(plate=2), *looks, quotes=[quote("plate", "bid", 10, 10, 7 * DAY)])
                found.append(self.both_ends("solvent"))
        self.assertEqual(seen, [[1000 + 100] * 2] * 4)
        self.assertEqual(unseen, [[1000 + 100 - 100 * 8 // 10, 1000 + 100]] * 4)

    def test_805_a_sale_without_a_time(self):
        self.says(805, "On day 1 they cost 9 × 80 ÷ 10 = 72 cr, and 10 + 60 − 72 = −2 cr. Since day 2 they cost 9 × 120 ÷ 30 = 36 cr, and 10 + 60 − 36 = +34 cr.")
        works, water = [purpose("shop", "standing", "earn"), purpose("mine", "standing", "make", water=10)], goods("water", 10, 80, place="aurora")
        sold, more = sell("s", 3 * DAY, "water", 9, 60, purpose="shop"), buy("b", 2 * DAY, "water", 20, 40, party="kestrel", purpose="mine")
        found = []
        for time in (str(DAY), str(3 * DAY), None):
            self.close(begins(1000, water), earn("e", HOUR, 10, purpose="shop"), more, {**sold, "effectiveMs": time}, count("c", 7 * DAY, 1030), shelf(water=21), purposes=works)
            found.append(self.both_ways("shop")[1:])
        self.assertEqual(found[:2], [([10 + 60 - 72] * 2,) * 2, ([10 + 60 - 36] * 2,) * 2])
        waste, late = use("w", DAY, "plate", 9, "waste", purpose="mine"), {**buy("b", 2 * DAY, "plate", 10, 100, party="kestrel", purpose="mine"), "effectiveMs": None}
        self.close(begins(1000, goods("plate", 10, 10, place="aurora")), waste, late, sell("s", 3 * DAY, "plate", 1, 8, purpose="shop"), count("c", 7 * DAY, 908), shelf(plate=10), purposes=works)
        found.append(self.both_ways("shop")[1:])
        self.settles("E20", found[2:], [([-2, 34],) * 2, ([-2, 7],) * 2])

    def test_805_nobody_counted_anything(self):
        self.says(805, "A thing can be lost only once: together its open items take at most its carrying amount.")
        found = []
        for shown in (["receipt-s"], []):
            self.close(begins(1000, goods("plate", 10, 80, place="aurora")), {**sell("s", DAY, "plate", 5, 60), "evidence": shown})
            found.append([int(self.answer(name)["low"]) for name in ("solvent", "earned")])
        self.assertEqual(found.pop(0), [0, -cr(1080)])
        self.settles("E11", found[0], [0, -cr(1080)])

    def test_805_one_receipt_twice(self):
        self.says(805, "The books show 50 + 50 = 100 cr. At worst it was one deal, 100 − 50 = 50 cr.")
        found = []
        for time, name in ((DAY, "berths"), (DAY + 60_000, "berths"), (DAY, "guests")):
            rents = [{**event(key, "earn", when, {"services": [{"as": "berth"}], "by": [line("receivable", 50, lot="claim-1")]}, place="aurora", party="vega", purpose=work), "evidence": ["receipt-a"]}
                     for key, when, work in (("a", DAY, "berths"), ("b", time, name))]
            self.close(begins(1000), earn("old", HOUR, 200), *rents, count("c", 7 * DAY, 1200), purposes=[purpose(work, "standing", "earn") for work in ("berths", "guests")])
            found.append([int(self.answer("earned")[end]) for end in ("low", "value", "high")])
        self.assertEqual(found.pop(0), [cr(200 + 50), cr(200 + 100), cr(200 + 100)])
        self.settles("D92", found, [[cr(200 + 50), cr(200 + 100), cr(200 + 100)]] * 2)
        self.assertEqual([self.both_ways(work)[2] for work in ("berths", "guests")], [[50, 50], [0, 50]])
        self.settles("E69", [self.both_ways(work)[1] for work in ("berths", "guests")], [[50, 50], [0, 50]])

    def test_806_paid_after_the_end(self):
        self.says(806, "On day 15 Vega pays 150 cr. The report shows 200 cr owed and doubts 200 − 150 = 50 cr.")
        week = 7 * DAY
        sold = event("s", "sell", DAY, {"goods": [goods("plate", 10, 200)], "by": [line("receivable", 200, lot="claim-1")]}, place="aurora", party="vega")
        paid = event("p", "collect", 15 * DAY, {"from": [line("receivable", 150, lot="claim-1")], "to": [CASH]}, party="vega")
        self.close(begins(1000), buy("b", HOUR, "plate", 10, 80), sold, count("c", 2 * week, 1000 - 80), paid,
                   period={"fromMs": str(week), "toMs": str(2 * week), "knownByMs": str(16 * DAY)})
        self.assertEqual(self.holds("receivables"), cr(200))
        self.settles("D89", [int(row["amount"]) for row in self.statement["doubts"] if row["kind"] == "sits-still"], [cr(200 - 150)])

    def test_312_money_for_one_night(self):
        self.says(312, "At the close of day 7 the assets are 100 + 500 = 600 cr and the debts 300 + 500 = 800 cr, and 600 − 800 = −200 cr.")
        back = event("out", "pay", 9 * DAY, {"from": [cash(500)], "to": [{"as": "distributed"}]}, party="pilot-5")
        self.one_night(back, known=10)
        self.settles("D77", [self.holds("contributed"), int(self.answer("solvent")["value"])], [0, cr(600 - 800)])

    def test_303_set_aside(self):
        self.says(303, "Whichever they are, they cost 10 × 200 ÷ 20 = 100 cr, and 80 − 100 = −20 cr.")
        found = []
        for word in ("reserve", "ask", "contract"):
            kept = begin("keep", HOUR, word, "kept-1", "aurora", goods("plate", 10))
            sold = event("s", "sell", 2 * DAY, {"goods": [goods("plate", 10, 80)], "by": [CASH], "from": {"lot": "kept-1"}}, place="aurora", party="vega")
            self.close(begins(1000, goods("plate", 10, 50, place="aurora")), kept, buy("b", DAY, "plate", 10, 150), sold)
            found.append(self.net())
        queued = begin("keep", HOUR, "job", "kept-1", "aurora", goods("plate", 10))
        starts = event("s", "use", 2 * DAY, {"goods": [goods("plate", 10)], "from": {"lot": "kept-1"}}, lot="kept-1", place="aurora")
        self.close(begins(1000, goods("plate", 10, 50, place="aurora")), queued, buy("b", DAY, "plate", 10, 150), starts)
        found.append(-self.holds("work-in-progress"))
        self.settles("D78", found, [cr(80 - 100)] * 3 + [-cr(100)])

    def test_805_always_a_little_late(self):
        self.says(805, "At worst this week will be corrected like the last one, 20 − 28 = −8 cr, and the answer is open.")
        week, rows = 7 * DAY, [begins(1000)]
        for number, late in enumerate((0, 25, 30, 28, 0)):
            rows += [earn(f"s{number}", number * week + DAY, 20 + late)]
            rows += [spend(f"f{number}", number * week + 3 * DAY, "fuel", late, known=(number + 1) * week + 2 * DAY)] if late else []
        cash_now = cr(1000 + 20 * 5)
        self.close(*rows, event("c", "count", 5 * week, {"cash": [{"place": "treasury", "amount": str(cash_now)}]}),
                   period={"fromMs": str(4 * week), "toMs": str(5 * week), "knownByMs": str(5 * week + DAY)},
                   prior={"fromMs": str(3 * week), "toMs": str(4 * week), "knownByMs": str(4 * week + DAY)})
        self.assertEqual([self.net(), self.change("corrections")], [cr(20), -cr(28)])
        said = self.answer("earned")
        self.settles("D72", [said["low"], said["firm"]], [str(-cr(28 - 20)), False])

    def test_805_an_input_without_a_price(self):
        self.says(805, "At worst the lamps cost 20 + 10 × 3 = 50 cr, and 60 − 50 = +10 cr still pays.")
        used, end = [goods("wire", 10), goods("crystal", 10)], 7 * DAY - HOUR
        rows = [begins(1000, goods("wire", 10, 20, place="foundry"), goods("crystal", 10, None, place="foundry")),
                begin("j", HOUR, "job", "job-1", "foundry", *used, purpose="lamps"),
                event("w", "use", 2 * HOUR, {"goods": used, "from": {"lot": "job-1"}}, lot="job-1", purpose="lamps"),
                lands("y", DAY, "job-1", "foundry", goods("lamp", 10), purpose="lamps"), sell("s", 2 * DAY, "lamp", 10, 60, place="foundry", purpose="lamps")]
        self.close(*rows, purposes=[purpose("lamps", "standing", "earn")], quotes=[quote("crystal", "ask", 3, 100, end, "foundry"), quote("lamp", "ask", 9, 100, end, "foundry")])
        said = self.answer("pays:purpose:lamps")
        self.assertEqual([self.verdict("lamps"), said["value"]], ["pays", str(cr(60 - 20))])
        self.settles("D29", [said["low"], said["firm"]], [str(cr(60 - 50)), True])

    def test_805_a_sure_loss_stays_sure(self):
        self.says(805, 'With 50 cr of upkeep the best it can have made is 20 − 50 = −30 cr, so "no" is certain.')
        rows = lambda upkeep: [begins(1000, goods("crate", 10, None, place="aurora")), spend("u", HOUR, "upkeep", upkeep, purpose="shop"), sell("s", DAY, "crate", 10, 20, purpose="shop")]
        self.close(*rows(5), purposes=[purpose("shop", "standing", "earn")])
        self.assertEqual([self.verdict("shop"), self.answer("pays:purpose:shop")["firm"]], ["unknown", False])
        self.close(*rows(50), purposes=[purpose("shop", "standing", "earn")])
        said = self.answer("pays:purpose:shop")
        self.assertEqual([self.verdict("shop"), said["high"], said["answer"]], ["costs", str(-cr(50 - 20)), "no"])
        self.settles("D27", said["firm"], True)

    def test_806_the_lowest_cash(self):
        self.says(806, "| Lowest, on day 5 | 4 |", "| Closing | 152 |")
        self.close(begins(100), spend("p", 4 * DAY + HOUR, "upkeep", 96), earn("s", 5 * DAY + HOUR, 148))
        lowest = self.statement["liquidity"]["lowest"]
        self.assertEqual([self.holds("cash"), lowest["amount"], int(lowest["atMs"]) // DAY + 1], [cr(152), str(cr(4)), 5])

    def test_806_undone_on_the_next_day(self):
        self.says(806, "The report for days 1 to 7 shows no sale. The plates stand there at 80 cr, and 100 cr are owed to Vega.")
        back = event("b", "buy", 7 * DAY + HOUR, {"goods": [goods("plate", 10, 101, of="s")], "by": [CASH]}, place="aurora", party="vega")
        self.close(begins(1000), buy("p", HOUR, "plate", 10, 80), sell("s", 6 * DAY + HOUR, "plate", 10, 100), count("c", 7 * DAY, 1020), back)
        self.assertEqual([row["entries"] for kind in ("round-trip", "after-the-period") for row in self.notes(kind)], [["s", "b"], ["b"]])
        owed = sum(int(row["closing"]) for row in self.statement["position"] if row["element"] == "liability")
        self.settles("E02", [self.net(), self.earned("sales"), self.holds("stock"), owed], [0, 0, cr(80), cr(100)])

    def test_806_seen_and_not_said(self):
        self.says(806, "The next report prints it as a correction that had been seen 9 − 8 = 1 day before the cutoff.")
        periods = [{"fromMs": str(first * DAY), "toMs": str((first + 7) * DAY), "knownByMs": str((first + 9) * DAY)} for first in (0, 7)]
        told = []
        for seen in (8, 10):
            lost = {**spend("late", 6 * DAY, "fuel", 40, known=10 * DAY), "observedMs": str(seen * DAY)}
            self.close(begins(1000), lost, prior=periods[0], period=periods[1])
            self.assertEqual(self.change("corrections"), -cr(40))
            told.append([(note["kind"], note["side"], note["amount"]) for note in self.statement["notes"]])
        self.settles("D39", told[0] != told[1], True)

    def test_806_periods_that_do_not_touch(self):
        self.says(806, "Periods touch each other and leave no gap. A change of length is a change of a choice ([803]).")
        week, said = {"fromMs": str(7 * DAY), "toMs": str(14 * DAY), "knownByMs": str(15 * DAY)}, []
        for first, last in ((0, 7), (0, 5), (4, 7)):
            self.close(begins(1000), buy("b", 8 * DAY, "water", 1, 10), period=week, prior={"fromMs": str(first * DAY), "toMs": str(last * DAY), "knownByMs": str((last + 1) * DAY)})
            said.append([(row["kind"], row["side"]) for row in self.statement["notes"]] + [row["reason"] for row in self.statement["reasons"]])
        self.settles("D06", [said[0] != other for other in said[1:]], [True, True])


    def test_1001_an_easy_goal(self):
        self.says(1001, "Beside the goal the report prints the 20, and that the goal was lowered by 20 − 5 = 15.")
        week = 7 * DAY
        moved = [event(name, "achieve", when, {"results": [{"metric": "crates", "amount": amount}]}, purpose="haul") for name, when, amount in (("last", DAY, "20"), ("this", week + DAY, "6"))]
        self.close(begins(1000), *moved, purposes=[purpose("haul", "standing", "move", crates=5)], prior={"fromMs": "0", "toMs": str(week), "knownByMs": str(week + DAY)},
                   period={"fromMs": str(week), "toMs": str(2 * week), "knownByMs": str(2 * week + DAY)})
        self.assertEqual(self.verdict("haul"), "serves")
        [row] = [row for haul in self.flows["purposes"] if haul["id"] == "haul" for row in haul["back"] if row["unit"] == "metric:crates"]
        self.assertEqual((row["amount"], row["goal"]), ("6", "5"))
        self.settles("D51", '"20"' in json.dumps(row), True)

    def test_1001_work_for_another_purpose(self):
        self.says(1001, "It keeps the first purpose readable, and the report prints the amount that was moved.")
        end = lambda name: {"account": "expense:fuel", "purpose": name}
        moved = event("m", "post", 2 * DAY, {"moves": [{"unit": "cr", "amount": str(cr(3)), "from": end("borealis-run"), "to": end("guest-water")}]})
        self.close(begins(1000), spend("f", DAY, "fuel", 9, purpose="borealis-run"), moved, purposes=[purpose("borealis-run", "order", "move"), purpose("guest-water", "standing", "earn")])
        self.assertEqual([[row["amount"], row["entries"]] for row in self.notes("other-purpose")], [[str(cr(3)), ["m"]]])
        self.assertEqual({row["id"]: row["result"] for row in self.flows["purposes"]}, {"borealis-run": str(-cr(9 - 3)), "guest-water": str(-cr(3))})

    def test_1003_the_officer_is_paid(self):
        self.says(1003, "7. Print each payment to the officer who answers for it, because nobody else agreed.")
        rows = [begins(1000), spend("wage", DAY, "labor", 12, party="pilot-2", purpose="haul"), result("haul", DAY, "crates", 20)]
        self.close(*rows, purposes=[purpose("haul", "order", "move", crates=20)])
        self.assertEqual(self.verdict("haul"), "serves")
        self.settles("D50", any("wage" in row["entries"] for row in self.flows["findings"]), True)

    def test_1003_what_is_left_to_spend(self):
        self.says(1003, "Remaining: 100 − 30 − 45 = 25 cr. Paid 40 cr of what was charged, so 45 − 40 = 5 cr are owed.")
        accepted = event("c", "begin", HOUR, {"as": "contract", "committed": str(cr(30))}, lot="crane-1", party="vega", purpose="second-tank")
        billed = event("b", "spend", DAY, {"by": [line("payable", 45, lot="bill-1")], "into": [line("upkeep", 45)]}, party="vega", purpose="second-tank")
        paid = event("p", "pay", 2 * DAY, {"from": [CASH], "to": [line("payable", 40, lot="bill-1")]}, party="vega")
        self.close(begins(1000), accepted, billed, paid, purposes=[purpose("second-tank", "project", "build")])
        limits = next(row for row in self.flows["purposes"] if row["id"] == "second-tank")["authority"]
        self.assertEqual([limits[key] for key in ("ceiling", "committed", "charged", "remaining")], [str(cr(amount)) for amount in (100, 30, 45, 25)])
        self.assertEqual(self.holds("payables"), cr(5))

    def counter(self, name):
        return next(row for row in self.statement["public"] if row["metric"] == name)

    def test_606_what_the_books_do_not_keep(self):
        self.says(606, "A list with nothing in it says \"none\", so that a reader can tell empty from forgotten.")
        self.close(begins(1000))
        named = " ".join(gap for row in self.statement["lists"] for gap in row["notKept"])
        self.settles("D88", [word for word in ("controls", "private", "departs", "game version", "empty the treasury") if word not in named], [])

    def test_1009_who_puts_in_and_who_takes_out(self):
        self.says(1009, "| `pilot-1` | 40 | 10 | 40 − 10 = 30 | 12 | 40 | Ship, 80 cr |", "| `pilot-2` | 0 | 25 | 0 − 25 = −25 | 0 | 6 | Nothing |")
        first = event("start", "open", 0, {"balances": [cash(1000)], "plant": [{"lot": "ship-1", "item": "hauler", "place": "hold:hauler-1", "amount": str(cr(80))}]})
        out = [event(f"out-{name}", "pay", DAY, {"from": [CASH], "to": [line("distributed", amount)]}, party=name) for name, amount in (("pilot-1", 10), ("pilot-2", 25))]
        into = event("in", "collect", 2 * DAY, {"from": [{"as": "contributed"}], "to": [cash(40)]}, party="pilot-1")
        worked = [{**hours(f"h-{name}", 4 * DAY, work=amount), "at": {"actor": name}} for name, amount in (("pilot-1", 40), ("pilot-2", 6))]
        self.close(first, *out, into, spend("w", 3 * DAY, "labor", 12, party="pilot-1"), *worked, count("c", 7 * DAY, 1000 - 35 + 40 - 12),
                   places=[place("treasury"), place("pilot-1"), place("hold:hauler-1", "pilot-1"), place("pilot-2")])
        found = {row["member"]: [int(row[name]) for name in ("paidIn", "takenOut", "net", "paidForWork", "holds")] for row in self.statement["members"]}
        self.assertEqual(found, {"pilot-1": [cr(40), cr(10), cr(30), cr(12), cr(80)], "pilot-2": [0, cr(25), -cr(25), 0, 0]})
        self.assertEqual({row["pilot"]: int(row["time"]["working"]) // HOUR for row in self.flows["pilots"] if row["time"].get("working")}, {"pilot-1": 40, "pilot-2": 6})

    def test_1009_what_a_pilot_holds(self):
        self.says(1009, "If it lists none, what the pilot holds is unknown and not zero.")
        first = event("start", "open", 0, {"balances": [cash(1000)], "plant": [{"lot": "ship-1", "item": "hauler", "place": "hold:hauler-1", "amount": str(cr(80))}],
                                           "goods": [goods("plate", 5, 40, place="locker-1")]})
        found = []
        for places in ([place("treasury"), place("pilot-1"), place("hold:hauler-1", "pilot-1"), place("locker-1", "pilot-1")], []):
            self.close(first, places=places)
            found += [row["holds"] for row in self.statement["members"] if row["member"] == "pilot-1"]
        self.assertEqual(found.pop(0), str(cr(80 + 40)))
        self.settles("D87", found, [None])

    def test_1101_the_bridge_to_a_public_counter(self):
        self.says(1101, "The counters must rise by 90 − 30 + 12 + 20 + 8", "Print no such number if something for the bridge was never recorded.")
        ship = {"lot": "ship-1", "item": "hauler", "amount": str(cr(80))}
        week = [event("start", "open", 0, {"balances": [cash(1000)], "plant": [ship]}), buy("a", HOUR, "plate", 10, 100), sell("s", DAY, "plate", 1, 20),
                event("b", "buy", 3 * DAY, {"goods": [goods("plate", 1, 21, of="s")], "by": [CASH]}, place="aurora", party="vega"),
                sell("t", 4 * DAY, "plate", 5, 90), event("x", "lose", 5 * DAY, {"cause": "raid", "plant": [{"lot": "ship-1"}]})]
        self.close(*week)
        self.assertEqual([self.earned("sales"), self.earned("casualties")], [cr(90), cr(80)])
        sales, ships = self.counter("exchange_credits_earned"), self.counter("ships_lost")
        self.settles("D26", [sales["line"], sales["amount"], sales["mustShow"], ships["amount"]], [str(cr(90)), str(cr(90 + 20)), None, "1"])
        self.assertEqual(sales["notRecorded"], ["away-from-exchanges", "between-members", "by-faction-orders", "own-account"])
        told = {"by-faction-orders": -30, "away-from-exchanges": 0, "between-members": 12, "own-account": 8}
        about = {"subject": "faction:lantern", "metric": "exchange_credits_earned"}
        self.close(*week, public={"subjects": [{"id": "faction:lantern"}], "bridge": [{**about, "why": why, "amount": str(cr(amount))} for why, amount in told.items()]})
        sales = self.counter("exchange_credits_earned")
        self.assertEqual({row["why"]: int(row["amount"]) for row in sales["bridge"]}, {"taken-back": cr(20), **{why: cr(amount) for why, amount in told.items()}})
        self.assertEqual([sales["line"], sales["mustShow"], sales["notRecorded"]], [str(cr(90)), str(cr(100)), []])

    def test_1101_goods_that_went_back_to_their_seller(self):
        self.says(1101, "| On an exchange and matched with a purchase. The report takes them out ([317] (6)) | 20 |")
        self.says(606, "what their prices gave the group and cost it, round trips, parties that both bought and sold")
        about, reasons = {"subject": "faction:lantern", "metric": "exchange_credits_earned"}, ("by-faction-orders", "away-from-exchanges", "between-members", "own-account")
        public, found = {"subjects": [{"id": "faction:lantern"}], "bridge": [{**about, "why": why, "amount": "0"} for why in reasons]}, []
        for start, week, left in ((begins(1000), [buy("b", DAY, "plate", 10, 80, party="vega"), sell("s", 3 * DAY, "plate", 10, 120)], 0),
                                  (begins(1000, goods("plate", 10, 100, place="aurora")), [sell("s", DAY, "plate", 10, 120), buy("b", 3 * DAY, "plate", 10, 80, party="vega")], 10)):
            self.close(start, *week, count("c", 7 * DAY, 1040), shelf(plate=left), public=public)
            sales = self.counter("exchange_credits_earned")
            found.append([sales["line"], sales["mustShow"], [row["subject"] for row in self.notes("round-trip")]])
        want = ["0", str(cr(120)), ["vega"]]
        self.assertEqual(found[1], want)
        self.settles("E50", found[0], want)


if __name__ == "__main__":
    PROGRAM = str(Path(sys.argv.pop(1)).resolve())
    unittest.main(verbosity=2)
