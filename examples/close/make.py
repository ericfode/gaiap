"""Write the hand-worked closes of the Lantern world: python3 examples/close/make.py"""

import json
import pathlib

from notation import DAY, entry, lines, mv, page, policy, purpose

HERE = pathlib.Path(__file__).parent
CASES = {}

PLACES = [{"id": "aurora", "parent": None, "kind": "station"}, {"id": "borealis", "parent": None, "kind": "station"},
          {"id": "foundry", "parent": None, "kind": "refinery"}, {"id": "treasury", "parent": None, "kind": "account"}]
PARTIES = [{"id": "guests", "kind": "autonomous"}, {"id": "vega", "kind": "independent"}, {"id": "kestrel", "kind": "independent"}]


def case(make):
    CASES[make.__name__.replace("_", "-")] = make
    return make


def stock(item, units, cost, place):
    return [mv(cost, "cr", "equity:opening", f"asset:stock item={item} place={place}"),
            mv(units, f"item:{item}", f"in:opening place={place}", f"held:free place={place}")]


def cash(amount, place="treasury"):
    return [mv(amount, "cr", "equity:opening", f"asset:cash place={place}")]


def count(key, day, amount, unit, place, before=0, **extra):
    item = {"item": unit[5:]} if unit.startswith("item:") else {}
    moves = [mv(1, "count", "memo:contra", "memo:counted")]
    if amount > before:
        moves.append(mv(amount - before, unit, "memo:contra", "memo:counted"))
    if amount < before:
        moves.append(mv(before - amount, unit, "memo:counted", "memo:contra"))
    return entry(key, "count", day * DAY, moves, place=place, **item, **extra)


def quote(item, place, side, price, depth, day):
    return {"item": item, "place": place, "side": side, "price": str(price), "depth": None if depth is None else str(depth), "atMs": str(day * DAY)}


@case
def station():
    books = [entry("open", "open", 0, cash(10000) + stock("water", 10, 10000, "aurora"))]
    for n in range(1, 5):
        books.append(entry(f"guest-{n}", "serve", n * DAY, [
            mv(1300, "cr", "revenue:service", "asset:cash place=treasury"),
            mv(1000, "cr", "asset:stock item=water", "expense:supplies item=water", "allocated"),
            mv(1, "item:water", "held:free", "out:used"),
            mv(1, "metric:guests", "outcome:measured", "outcome:achieved")],
            place="aurora", purpose="guest-water", actor="pilot-1", party="guests"))
    books.append(count("count-cash", 7, 15200, "cr", "treasury"))
    books.append(count("count-water", 7, 6, "item:water", "aurora"))
    rules = policy(7 * DAY, materiality="1000", places=PLACES, parties=PARTIES, purposes=[purpose("guest-water", goals=[("guests", 4)])],
                   uses=[{"item": "water", "place": "aurora", "designation": "supply"}],
                   quotes=[quote("water", "aurora", "ask", 1400, 5, 7)])
    expect = {
        "status": "closed",
        "position/cash/opening": 10000, "position/cash/closing": 15200, "position/stock/opening": 10000, "position/stock/closing": 6000,
        "position/opening/closing": 20000, "position/result/closing": 1200,
        "performance/services/amount": 5200, "performance/supplies/amount": 4000, "performance/supplies/basis/allocated": 4000,
        "result/net": 1200, "result/repeatable": 1200, "result/once": 0,
        "cash/operating|services/amount": 5200, "liquidity/opening": 10000, "liquidity/operating": 5200, "liquidity/closing": 15200,
        "equity/opening/amount": 20000, "equity/result/amount": 1200, "equity/closing/amount": 21200, "equity/corrections/amount": None,
        "resources/water|aurora/opening": 10, "resources/water|aurora/out/used": 4, "resources/water|aurora/closing": 6,
        "resources/water|aurora/counted": 6, "resources/water|aurora/difference": 0, "resources/water|aurora/cost": 6000,
        "resources/water|aurora/use": "supply", "resources/water|aurora/lowest/amount": 6, "resources/water|aurora/lowest/atMs": 4 * DAY,
        "liquidity/lowest/amount": 10000, "liquidity/lowest/atMs": 0, "counts/item:water|aurora/state": "agrees", "counts/item:water|aurora/ageMs": 0,
        "notes/attribution|cost-with-a-purpose/amount": 4000, "notes/attribution|cost-with-a-purpose/of": 4000,
        "notes/attribution|revenue-with-a-known-party/amount": 5200,
        "outcomes/guest-water|guests/achieved": 4, "outcomes/guest-water|guests/goal": 4, "outcomes/guest-water|guests/state": "reached",
        "outcomes/guest-water|guests/cost": 4000, "purposes/guest-water/net": 1200, "places/aurora/net": 1200, "parties/guests/revenue": 5200,
        "verdicts/earned/answer": "yes", "verdicts/earned/firm": True, "verdicts/in-stock:water:aurora/value": 6,
        "values/water/asks/0/price": 1400, "values/water/reachable": 0, "replacement": None}
    return [("", books, rules, expect)]


@case
def purchase_and_sale():
    books = [
        entry("open", "open", 0, cash(30000)),
        entry("buy-1", "buy", DAY, [
            mv(10000, "cr", "asset:cash place=treasury", "asset:stock item=meal"),
            mv(10, "item:meal", "in:bought", "held:free")], place="aurora", party="vega"),
        entry("sell-1", "sell", 2 * DAY, [
            mv(6000, "cr", "revenue:goods item=meal", "asset:cash place=treasury"),
            mv(200, "cr", "asset:cash place=treasury", "expense:fee item=meal"),
            mv(4000, "cr", "asset:stock item=meal", "expense:goods item=meal", "allocated"),
            mv(4, "item:meal", "held:free", "out:sold")], place="aurora", party="guests"),
        count("count-cash", 3, 25800, "cr", "treasury"), count("count-meal", 3, 6, "item:meal", "aurora")]
    rules = policy(4 * DAY, materiality="1000", places=PLACES, parties=PARTIES, uses=[{"item": "meal", "place": None, "designation": "sale"}],
                   quotes=[quote("meal", "aurora", "ask", 1400, 9, 1), quote("meal", "aurora", "bid", 1450, 6, 3)])
    expect = {
        "status": "closed",
        "position/cash/closing": 25800, "position/stock/closing": 6000, "performance/sales/amount": 6000,
        "performance/cost-of-sales/amount": 4000, "performance/fees/amount": 200, "result/net": 1800,
        "cash/operating|stock/amount": -10000, "cash/operating|sales/amount": 6000, "cash/operating|fees/amount": -200,
        "liquidity/operating": -4200, "resources/meal|aurora/in/bought": 10, "resources/meal|aurora/out/sold": 4,
        "resources/meal|aurora/closing": 6, "resources/meal|aurora/earned": 6000, "resources/meal|aurora/released": 4000,
        "resources/meal|aurora/value/added": 10000, "resources/meal|aurora/value/released": 4000,
        "values/meal/asks/0/price": 1400, "values/meal/asks/0/stale": True, "values/meal/bids/0/stale": False, "notes/stale-price|ask/names/0": "meal:aurora",
        "counts/item:meal|aurora/ageMs": DAY, "values/meal/covered": 6, "values/meal/untested": 0, "values/meal/reachable": 6, "values/meal/proceeds": 8700, "values/meal/impairment": 0,
        "public/trades_completed|faction:lantern/amount": 2, "public/exchange_credits_earned|faction:lantern/amount": 6000,
        "public/credits_spent|faction:lantern/amount": 10200}
    return [("", books, rules, expect)]


@case
def two_sites():
    books = [entry("open", "open", 0, cash(1000) + stock("plate", 10, 1000, "aurora") + stock("plate", 10, 1000, "borealis")
                   + stock("relic", 4, 1600, "aurora")),
             count("count-cash", 1, 1000, "cr", "treasury"), count("count-plate-a", 1, 10, "item:plate", "aurora"),
             count("count-plate-b", 1, 10, "item:plate", "borealis"), count("count-relic", 1, 4, "item:relic", "aurora")]
    sale = [{"item": item, "place": None, "designation": "sale"} for item in ("plate", "relic")]
    rules = policy(2 * DAY, start=1, materiality="100", places=PLACES, uses=sale,
                   quotes=[quote("plate", "borealis", "bid", 200, 10, 2), quote("relic", "aurora", "bid", 300, 9, 1)])
    expect = {
        "status": "provisional",
        "values/plate/units": 20, "values/plate/reachable": 10, "values/plate/proceeds": 2000, "values/plate/unmatched": 10,
        "values/plate/impairment": 0, "values/plate/covered": 10, "values/plate/untested": 10, "notes/policy-gap|price-not-tested/names/0": "plate", "values/relic/proceeds": 1200, "values/relic/impairment": 400,
        "result/net": 0, "position/stock/closing": 3600,
        "doubts/impairment-indicated|-|relic|-/amount": 400, "doubts/impairment-indicated|-|relic|-/material": True,
        "verdicts/earned/low": -400, "verdicts/earned/high": 0, "verdicts/earned/answer": "even", "verdicts/earned/atLow": "no"}
    return [("", books, rules, expect)]


@case
def rise_and_fall():
    books = [
        entry("open", "open", 0, cash(50000)),
        entry("rise", "unknown", DAY, [mv(10000, "cr", "equity:unidentified", "asset:cash", "unexplained")], place="treasury"),
        entry("fall", "unknown", 2 * DAY, [mv(10000, "cr", "asset:cash", "equity:unidentified", "unexplained")], place="treasury"),
        count("count-cash", 3, 50000, "cr", "treasury")]
    rules = policy(4 * DAY, places=PLACES)
    expect = {
        "status": "provisional",
        "position/cash/closing": 50000, "result/net": 0, "equity/unidentified/amount": 0, "equity/closing/amount": 50000,
        "cash/unidentified|unidentified/in": 10000, "cash/unidentified|unidentified/out": 10000, "cash/unidentified|unidentified/amount": 0,
        "notes/unidentified|in|unidentified|-/amount": 10000, "notes/unidentified|out|unidentified|-/amount": 10000,
        "notes/unidentified|in|unidentified|-/count": 1, "notes/unidentified|in|unidentified|-/oldestMs": DAY,
        "notes/unidentified|out|unidentified|-/oldestMs": 2 * DAY,
        "doubts/unidentified-receipt|treasury|-|-/amount": 10000, "doubts/unidentified-payment|treasury|-|-/amount": 10000,
        "verdicts/earned/value": 0, "verdicts/earned/low": -10000, "verdicts/earned/high": 10000, "verdicts/earned/firm": False,
        "verdicts/solvent/low": 40000, "verdicts/solvent/high": 60000}
    return [("", books, rules, expect)]


@case
def freight():
    lot = "ship-1"
    producer = [
        entry("open", "open", 0, cash(2000) + stock("plate", 6, 6000, "foundry"), entity="foundry"),
        entry("depart", "send", DAY, [
            mv(6000, "cr", "asset:stock item=plate place=foundry", f"asset:stock item=plate place=hold:kestrel lot={lot}"),
            mv(6, "item:plate", "held:free place=foundry", f"held:transit place=hold:kestrel lot={lot}"),
            mv(800, "cr", "asset:cash place=treasury", f"asset:restricted place=treasury lot={lot} party=kestrel")], entity="foundry"),
        entry("deliver", "sell", 3 * DAY, [
            mv(9000, "cr", "revenue:goods item=plate place=aurora", f"asset:receivable lot={lot} party=vega", "agreed"),
            mv(6000, "cr", f"asset:stock item=plate place=hold:kestrel lot={lot}", "expense:goods item=plate place=aurora", "allocated"),
            mv(800, "cr", f"asset:restricted place=treasury lot={lot} party=kestrel", "expense:freight place=aurora party=kestrel"),
            mv(6, "item:plate", f"held:transit place=hold:kestrel lot={lot}", "out:sold place=aurora")], party="vega", entity="foundry"),
        entry("paid", "receive", 5 * DAY, [mv(9000, "cr", f"asset:receivable lot={lot} party=vega", "asset:cash place=treasury")], entity="foundry")]
    buyer = [
        entry("open", "open", 0, cash(20000), entity="vega"),
        entry("accept", "commit", DAY, [mv(9000, "cr", "memo:contra", "memo:committed", "agreed")], lot=lot, party="foundry", entity="vega"),
        entry("arrive", "buy", 3 * DAY, [
            mv(9000, "cr", f"liability:payable lot={lot} party=foundry", "asset:stock item=plate", "agreed"),
            mv(6, "item:plate", "in:bought", "held:free"),
            mv(9000, "cr", f"memo:committed lot={lot} party=foundry", f"memo:contra lot={lot}", "agreed")], place="aurora", party="foundry", entity="vega"),
        entry("pay", "pay", 5 * DAY, [mv(9000, "cr", "asset:cash place=treasury", f"liability:payable lot={lot} party=foundry")], entity="vega")]
    carrier = [
        entry("open", "open", 0, cash(1000), entity="kestrel"),
        entry("load", "carry", DAY, [mv(6, "item:plate", "custody:owner", "held:custody")], place="hold:kestrel", lot=lot, party="foundry", entity="kestrel"),
        entry("unload", "carry", 3 * DAY, [
            mv(6, "item:plate", "held:custody", "custody:owner"),
            mv(800, "cr", "revenue:service", "asset:cash place=treasury")], place="hold:kestrel", lot=lot, party="foundry", entity="kestrel")]
    group = [
        entry("open", "open", 0, cash(2000, "treasury-foundry") + cash(20000, "treasury-aurora") + stock("plate", 6, 6000, "foundry")),
        entry("depart", "send", DAY, [
            mv(6000, "cr", "asset:stock item=plate place=foundry", f"asset:stock item=plate place=hold:kestrel lot={lot}"),
            mv(6, "item:plate", "held:free place=foundry", f"held:transit place=hold:kestrel lot={lot}"),
            mv(800, "cr", "asset:cash place=treasury-foundry", f"asset:restricted place=treasury-foundry lot={lot} party=kestrel")]),
        entry("arrive", "receive", 3 * DAY, [
            mv(6000, "cr", f"asset:stock item=plate place=hold:kestrel lot={lot}", "asset:stock item=plate place=aurora"),
            mv(800, "cr", f"asset:restricted place=treasury-foundry lot={lot} party=kestrel", "asset:stock item=plate place=aurora"),
            mv(6, "item:plate", f"held:transit place=hold:kestrel lot={lot}", "held:free place=aurora")]),
        entry("settle", "move", 5 * DAY, [mv(9000, "cr", "asset:cash place=treasury-aurora", "asset:cash place=treasury-foundry")])]
    after = {"places": PLACES, "materiality": "100000"}
    sold = {
        "performance/sales/amount": 9000, "performance/cost-of-sales/amount": 6000, "performance/freight/amount": 800, "result/net": 2200,
        "position/cash/closing": 10200, "position/receivables/closing": 0, "position/restricted/closing": 0, "position/stock/closing": 0,
        "cash/operating|receivables/amount": 9000, "cash/operating|freight/amount": -800, "liquidity/closing": 10200,
        "performance/sales/basis/agreed": 9000}
    waiting = {
        "result/net": 2200, "position/receivables/closing": 9000, "position/cash/closing": 1200, "verdicts/pays-debts/answer": "yes",
        "open/owed-to-us|receivables|ship-1|vega/amount": 9000, "open/owed-to-us|receivables|ship-1|vega/sinceMs": 3 * DAY,
        "open/owed-to-us|receivables|ship-1|vega/ageMs": DAY, "ageing/owed-to-us|receivables|cr/ages/three-days": 9000}
    moving = {
        "result/net": 0, "position/stock/closing": 6000, "position/restricted/closing": 800, "liquidity/free": 1200, "liquidity/restricted": 800,
        "resources/plate|hold:kestrel/states/transit": 6, "resources/plate|foundry/moved": -6, "resources/plate|hold:kestrel/moved": 6,
        "open/tied-up|in-transit|ship-1|-/amount": 6, "open/tied-up|stock|ship-1|-/amount": 6000, "open/tied-up|restricted|ship-1|kestrel/amount": 800}
    bought = {
        "position/stock/closing": 9000, "position/payables/closing": 0, "position/cash/closing": 11000, "result/net": 0,
        "resources/plate|aurora/in/bought": 6, "cash/operating|payables/amount": -9000, "public/trades_completed|faction:vega/amount": 1}
    promised = {
        "position/stock/closing": None, "open/promised-to-pay|committed|ship-1|foundry/amount": 9000,
        "notes/commitments|to-pay|-|memo:committed/amount": 9000, "notes/commitments|to-pay|-|memo:committed/oldestMs": DAY}
    carried = {
        "performance/services/amount": 800, "result/net": 800, "position/stock/closing": None,
        "custody/plate|hold:kestrel|ship-1|foundry/received": 6, "custody/plate|hold:kestrel|ship-1|foundry/returned": 6,
        "custody/plate|hold:kestrel|ship-1|foundry/closing": 0}
    joined = {
        "position/stock/closing": 6800, "result/net": 0, "position/cash/closing": 21200, "position/receivables/closing": None,
        "cash/operating|stock/amount": -800, "liquidity/operating": -800, "funds/free|treasury-foundry|-/moved": 8200,
        "funds/free|treasury-aurora|-/moved": -9000, "resources/plate|aurora/cost": 6800, "resources/plate|aurora/value/added": 800,
        "resources/plate|aurora/value/moved": 6000, "resources/plate|foundry/moved": -6, "resources/plate|aurora/moved": 6,
        "public/trades_completed|faction:lantern/amount": 0}
    return [("producer", producer, policy(7 * DAY, entity="foundry", **after), sold),
            ("producer-day-4", producer, policy(4 * DAY, entity="foundry", **after), waiting),
            ("producer-day-2", producer, policy(2 * DAY, entity="foundry", **after), moving),
            ("buyer", buyer, policy(7 * DAY, entity="vega", **after), bought),
            ("buyer-day-2", buyer, policy(2 * DAY, entity="vega", **after), promised),
            ("carrier", carrier, policy(7 * DAY, entity="kestrel", **after), carried),
            ("one-group", group, policy(7 * DAY, **after), joined)]


@case
def late_receipt():
    found = entry("explain", "classify", 2 * DAY, [mv(3000, "cr", "revenue:service place=aurora party=vega", "equity:unidentified", "observed", "gift:0")],
                  known=9 * DAY, place="treasury")
    books = [
        entry("open", "open", 0, cash(10000)),
        entry("gift", "unknown", 2 * DAY, [mv(3000, "cr", "equity:unidentified", "asset:cash", "unexplained")], place="treasury"),
        count("count-cash", 7, 13000, "cr", "treasury"), found, found]
    first = policy(7 * DAY, places=PLACES, parties=PARTIES)
    second = policy(7 * DAY, known=10 * DAY, places=PLACES, parties=PARTIES, prior=first["period"])
    issued = {
        "status": "provisional", "position/cash/closing": 13000, "result/net": 0, "position/unidentified/closing": 3000,
        "cash/unidentified|unidentified/amount": 3000, "notes/known-later|-|-|-/count": 1, "rules/repeats": 1}
    again = {
        "status": "restated", "position/cash/closing": 13000, "position/cash/basis/observed": 13000, "position/cash/basis/unexplained": 0,
        "result/net": 3000, "result/prior/then/net": 0, "result/prior/now/net": 3000, "position/unidentified/closing": 0,
        "performance/services/prior/then": 0, "performance/services/prior/now": 3000, "cash/operating|services/amount": 3000,
        "liquidity/unidentified": 0, "liquidity/closing": 13000, "notes/correction|revenue|services|-/amount": 3000,
        "notes/correction|equity|unidentified|-/amount": -3000, "notes/correction|equity|result|-/amount": 3000, "equity/corrections/amount": None,
        "equity/change-of-rules/amount": None}
    return [("issued", books, first, issued), ("restated", books, second, again)]


@case
def open_job():
    job = "job:plates-7"
    books = [
        entry("open", "open", 0, cash(5000) + stock("ore", 10, 3000, "foundry")),
        entry("start", "make", DAY, [
            mv(1800, "cr", "asset:stock item=ore", f"asset:stock item=ore lot={job}"),
            mv(6, "item:ore", "held:free", f"held:job lot={job}"),
            mv(500, "cr", "asset:cash place=treasury", f"asset:wip lot={job}")], place="foundry", purpose="plates", actor="pilot-2"),
        entry("feed", "make", 2 * DAY, [
            mv(1200, "cr", f"asset:stock item=ore lot={job}", f"asset:wip lot={job}", "allocated"),
            mv(4, "item:ore", f"held:job lot={job}", f"out:spent lot={job}")], place="foundry", purpose="plates", actor="pilot-2"),
        entry("yield", "make", 2 * DAY + 1, [
            mv(850, "cr", f"asset:wip lot={job}", "asset:stock item=plate", "allocated"),
            mv(2, "item:plate", f"in:made lot={job}", "held:free"),
            mv(2, "metric:plates", "outcome:measured", "outcome:achieved")], place="foundry", purpose="plates", actor="pilot-2"),
        count("count-cash", 7, 4500, "cr", "treasury"), count("count-ore", 7, 4, "item:ore", "foundry"), count("count-plate", 7, 2, "item:plate", "foundry")]
    closed = [{"revision": 1, "effectiveMs": "0", "admittedMs": "0", "status": "active", "officer": "steward", "authority": "vote-1", "ceiling": "4000"},
              {"revision": 2, "effectiveMs": str(3 * DAY), "admittedMs": str(3 * DAY), "status": "closed", "officer": "steward", "authority": "vote-2", "ceiling": "4000"}]
    rules = policy(7 * DAY, places=PLACES, purposes=[purpose("plates", level="project", aim="make", goals=[("plates", 4)], revisions=closed)])
    expect = {
        "status": "closed",
        "position/work-in-progress/closing": 850, "position/stock/closing": 2650, "position/cash/closing": 4500, "result/net": 0,
        "resources/ore|foundry/closing": 6, "resources/ore|foundry/states/free": 4, "resources/ore|foundry/states/job": 2,
        "resources/ore|foundry/out/spent": 4, "resources/ore|foundry/cost": 1800, "resources/plate|foundry/in/made": 2, "resources/plate|foundry/cost": 850,
        "open/tied-up|work-in-progress|job:plates-7|-/amount": 850, "open/tied-up|work-in-progress|job:plates-7|-/sinceMs": 2 * DAY,
        "open/tied-up|stock|job:plates-7|-/amount": 600, "open/tied-up|work-in-progress|job:plates-7|-/idleMs": 5 * DAY - 1,
        "counts/item:ore|foundry/books": 4, "counts/item:ore|foundry/state": "agrees", "outcomes/plates|plates/setMs": 0, "outcomes/plates|plates/begunMs": DAY,
        "open/tied-up|in-job|job:plates-7|-/amount": 2, "open/tied-up|in-job|job:plates-7|-/sinceMs": DAY,
        "cash/operating|work-in-progress/amount": -500, "outcomes/plates|plates/toDate": 2, "outcomes/plates|plates/missing": 2,
        "outcomes/plates|plates/state": "short", "public/items_crafted|faction:lantern/amount": 2}
    return [("", books, rules, expect)]


@case
def uncounted_tank():
    books = [entry("open", "open", 0, cash(9000) + stock("oxygen", 3, 600, "aurora")),
             entry("visit", "serve", DAY, [mv(2000, "cr", "revenue:service", "asset:cash place=treasury")], place="aurora", party="guests"),
             count("count-cash", 2, 11000, "cr", "treasury")]
    rules = policy(3 * DAY, places=PLACES, parties=PARTIES, uses=[{"item": "oxygen", "place": "aurora", "designation": "supply"}])
    expect = {
        "status": "provisional",
        "resources/oxygen|aurora/closing": 3, "resources/oxygen|aurora/counted": None, "resources/oxygen|aurora/difference": None,
        "counts/item:oxygen|aurora/state": "missing", "counts/cr|treasury/state": "agrees",
        "verdicts/in-stock:oxygen:aurora/answer": "yes", "verdicts/in-stock:oxygen:aurora/atLow": "no", "verdicts/in-stock:oxygen:aurora/firm": False,
        "doubts/uncounted|aurora|oxygen|-/amount": 3, "doubts/uncounted|aurora|oxygen|-/material": True,
        "doubts/uncounted|aurora|oxygen|-/why": "turns", "verdicts/earned/low": 1400, "verdicts/earned/firm": True}
    return [("", books, rules, expect)]


@case
def two_weeks():
    def sale(key, day, item, place, units, price, cost):
        return entry(key, "sell", day * DAY, [
            mv(units * price, "cr", f"revenue:goods item={item}", "asset:cash place=treasury"),
            mv(units * cost, "cr", f"asset:stock item={item}", f"expense:goods item={item}", "allocated"),
            mv(units, f"item:{item}", "held:free", "out:sold")], place=place, party="vega")

    def buy(key, day, item, place, units, price):
        return entry(key, "buy", day * DAY, [
            mv(units * price, "cr", "asset:cash place=treasury", f"asset:stock item={item}"),
            mv(units, f"item:{item}", "in:bought", "held:free")], place=place, party="vega")

    def fuel(key, day, amount):
        return entry(key, "burn", day * DAY, [mv(amount, "cr", "asset:cash place=treasury", "expense:fuel lot=ship:lamp-1")], place="aurora")

    def wear(key, kind, day, amount, known=0):
        return entry(key, kind, day * DAY, [mv(amount, "cr", "asset:wear lot=ship:lamp-1", "expense:wear lot=ship:lamp-1", "estimated")],
                     known=known * DAY, place="aurora")

    books = [
        entry("open", "open", 0, cash(100000) + stock("water", 20, 20000, "aurora") + stock("water", 20, 20000, "borealis")
              + stock("plate", 10, 20000, "aurora") + [mv(50000, "cr", "equity:opening", "asset:plant place=aurora lot=ship:lamp-1")]),
        sale("w1-water-a", 1, "water", "aurora", 10, 1500, 1000), sale("w1-water-b", 2, "water", "borealis", 5, 2000, 1000),
        sale("w1-plate", 3, "plate", "aurora", 4, 5000, 2000), fuel("w1-fuel", 4, 3000), wear("w1-wear", "wear", 6, 1000),
        entry("w1-fee", "fee", 3 * DAY, [mv(100, "cr", "asset:cash place=treasury", "expense:fee")], known=8 * DAY, place="aurora"),
        wear("w1-longer-life", "method", 7, 200, known=9),
        buy("w2-buy-water", 8, "water", "aurora", 10, 1200), buy("w2-buy-plate", 8, "plate", "aurora", 6, 2200), buy("w2-buy-relic", 8, "relic", "aurora", 2, 2000),
        sale("w2-water-a", 9, "water", "aurora", 8, 1400, 1100), sale("w2-water-b", 10, "water", "borealis", 12, 2000, 1000),
        sale("w2-plate", 11, "plate", "aurora", 3, 5200, 2100), sale("w2-relic", 12, "relic", "aurora", 1, 7000, 2000),
        fuel("w2-fuel", 12, 4500), wear("w2-wear", "wear", 13, 1200)]
    first = policy(7 * DAY, places=PLACES, parties=PARTIES)
    second = policy(14 * DAY, start=7 * DAY, places=PLACES, parties=PARTIES, prior=first["period"])
    one = {
        "result/net": 18000, "position/stock/closing": 37000, "position/cash/closing": 142000, "position/plant/closing": 49000,
        "position/plant/gross": 50000, "position/plant/contra": -1000, "equity/closing/amount": 228000,
        "resources/water|aurora/closing": 10, "resources/water|borealis/closing": 15, "resources/plate|aurora/closing": 6}
    two = {
        "result/net": 23000, "result/prior/then/net": 18000, "result/prior/now/net": 17700, "position/stock/closing": 37100,
        "position/cash/opening": 141900, "position/cash/closing": 166000, "position/cash/prior/then": 142000, "position/cash/prior/now": 141900,
        "equity/opening/amount": 228000, "equity/corrections/amount": -100, "equity/change-of-rules/amount": -200, "equity/result/amount": 23000, "equity/closing/amount": 250700,
        "notes/correction|expense|fees|-/amount": 100, "notes/correction|expense|depreciation|-/amount": 200,
        "notes/correction|expense|depreciation|-/method": 200, "notes/correction|expense|fees|-/method": 0,
        "notes/correction|equity|result|-/amount": -300, "notes/correction|equity|result|-/method": -200}
    return [("week-1", books, first, one), ("week-2", books, second, two)]


@case
def capital():
    shares, loan = "share:lantern-a", "loan-1"
    books = [
        entry("issue", "fund", DAY, [
            mv(30000, "cr", "equity:contributed party=pilot-1", "asset:cash"), mv(20000, "cr", "equity:contributed party=pilot-2", "asset:cash"),
            mv(600, shares, "holder:outstanding", "holder:register party=pilot-1"),
            mv(400, shares, "holder:outstanding", "holder:register party=pilot-2")], place="treasury"),
        entry("borrow", "fund", DAY, [mv(20000, "cr", "liability:borrowed", "asset:cash")], place="treasury", lot=loan, party="vega"),
        entry("accrue", "interest", 3 * DAY, [mv(500, "cr", "liability:interest", "expense:interest", "agreed")], lot=loan, party="vega"),
        entry("repay", "pay", 4 * DAY, [mv(5000, "cr", "asset:cash", "liability:borrowed"), mv(500, "cr", "asset:cash", "liability:interest")],
              place="treasury", lot=loan, party="vega"),
        entry("declare", "declare", 5 * DAY, [mv(3000, "cr", "liability:declared", "equity:distributed", "agreed")], lot="dividend-1"),
        entry("dividend", "pay", 6 * DAY, [mv(1000, "cr", "asset:cash", "liability:declared")], place="treasury", lot="dividend-1"),
        entry("transfer", "transfer", 6 * DAY, [mv(100, shares, "holder:register party=pilot-1", "holder:register party=pilot-2")]),
        entry("retire", "retire", 6 * DAY, [
            mv(2500, "cr", "asset:cash place=treasury", "equity:contributed party=pilot-2"),
            mv(50, shares, "holder:register party=pilot-2", "holder:outstanding")]),
        count("count-cash", 7, 61000, "cr", "treasury")]
    rules = policy(7 * DAY, places=PLACES, parties=PARTIES + [{"id": "pilot-1", "kind": "member"}, {"id": "pilot-2", "kind": "member"}])
    expect = {
        "status": "closed",
        "position/cash/closing": 61000, "position/borrowings/closing": 15000, "position/interest-due/closing": 0,
        "position/distributions-due/closing": 2000, "position/contributed/closing": 47500, "position/distributed/closing": -3000,
        "liquidity/financing": 61000, "liquidity/operating": 0, "cash/financing|contributed/amount": 47500, "cash/financing|borrowings/amount": 15000,
        "cash/financing|interest-due/amount": -500, "cash/financing|distributions-due/amount": -1000, "performance/finance-cost/amount": 500,
        "equity/contributed/amount": 47500, "equity/distributed/amount": -3000, "equity/result/amount": -500, "equity/closing/amount": 44000,
        "instruments/share:lantern-a/issued": 1000, "instruments/share:lantern-a/retired": 50, "instruments/share:lantern-a/transferred": 100,
        "instruments/share:lantern-a/closing": 950, "instruments/share:lantern-a/outstanding": 950, "instruments/share:lantern-a/holders": 2,
        "instruments/share:lantern-a/detail/0/closing": 500, "instruments/share:lantern-a/detail/1/closing": 450,
        "open/owed-by-us|borrowings|loan-1|vega/amount": 15000, "open/owed-by-us|distributions-due|dividend-1|-/amount": 2000,
        "verdicts/pays-debts/value": 44000, "verdicts/earned/answer": "no"}
    return [("", books, rules, expect)]


@case
def losses():
    ship = "ship:lamp-1"
    books = [
        entry("open", "open", 0, cash(8000) + stock("plate", 5, 500, "hold:lamp-1") + stock("relic", 3, 900, "aurora") + [
            mv(40000, "cr", "equity:opening", f"asset:plant place=hold:lamp-1 lot={ship}"),
            mv(10000, "cr", f"asset:wear place=hold:lamp-1 lot={ship}", "equity:opening")]),
        entry("owed", "serve", DAY, [mv(3000, "cr", "revenue:service", "asset:receivable lot=job-3", "agreed")], place="aurora", party="vega"),
        entry("wear", "wear", 2 * DAY, [mv(2000, "cr", "asset:wear", "expense:wear", "estimated")], place="hold:lamp-1", lot=ship),
        entry("raid", "lose", 3 * DAY, [
            mv(12000, "cr", "asset:plant", "asset:wear", "allocated"), mv(28000, "cr", "asset:plant", "expense:loss"),
            mv(500, "cr", "asset:stock item=plate lot=-", "expense:loss item=plate lot=-", "allocated"),
            mv(5, "item:plate", "held:free lot=-", "out:lost lot=-")], place="hold:lamp-1", lot=ship, purpose="borealis-run"),
        entry("premium", "pay", DAY, [mv(700, "cr", "asset:cash place=treasury", "expense:premium")], place="hold:lamp-1", lot=ship, party="kestrel"),
        entry("claim", "claim", 4 * DAY, [mv(25000, "cr", "memo:contra", "memo:claimed", "agreed")], lot=ship, party="kestrel"),
        entry("doubtful", "judge", 5 * DAY, [mv(600, "cr", "asset:allowance", "expense:credit", "estimated")], lot="job-3", party="vega"),
        entry("write-down", "judge", 5 * DAY, [mv(300, "cr", "asset:writedown item=relic", "expense:impairment item=relic", "estimated")], place="aurora"),
        count("count-cash", 6, 7300, "cr", "treasury"), count("count-relic", 6, 3, "item:relic", "aurora")]
    rules = policy(7 * DAY, places=PLACES, parties=PARTIES, purposes=[purpose("borealis-run", level="order", aim="move")],
                   uses=[{"item": "relic", "place": None, "designation": "sale"}])
    expect = {
        "status": "closed",
        "position/plant/closing": 0, "position/plant/opening": 30000, "position/receivables/closing": 2400, "position/receivables/gross": 3000,
        "position/receivables/contra": -600, "position/stock/closing": 600, "position/stock/gross": 900, "position/stock/contra": -300,
        "performance/services/amount": 3000, "performance/depreciation/amount": 2000, "performance/casualties/amount": 28500,
        "performance/casualties/repeats": False, "performance/impairment/amount": 300, "performance/uncollectible/amount": 600,
        "performance/insurance/amount": 700, "result/net": -29100, "result/repeatable": -300, "result/once": -28800,
        "notes/insurance-claims|asked-for|-|memo:claimed/amount": 25000, "open/claimed|claimed|ship:lamp-1|kestrel/sinceMs": 4 * DAY,
        "open/allowance|receivables|job-3|vega/amount": 600, "open/owed-to-us|receivables|job-3|vega/amount": 3000,
        "public/ships_lost|faction:lantern/amount": 1, "resources/plate|hold:lamp-1/out/lost": 5, "resources/relic|aurora/cost": 600,
        "equity/closing/amount": 10300, "notes/estimated|expense|depreciation|-/amount": 2000}
    return [("", books, rules, expect)]


@case
def faction():
    def fly(key, day, purpose_id, hours, actor):
        return entry(key, "fly", day * DAY, [mv(hours * 3600000, "ms", "time:available", "time:travel")], place="lane", purpose=purpose_id, actor=actor)

    books = [
        entry("open", "open", 0, cash(20000) + stock("ice", 8, 1600, "borealis")),
        entry("guest", "serve", DAY, [
            mv(5200, "cr", "revenue:service", "asset:cash place=treasury"), mv(4, "metric:guests", "outcome:measured", "outcome:achieved")],
            place="aurora", purpose="guest-water", party="guests", actor="pilot-1"),
        entry("crew", "pay", DAY, [mv(1000, "cr", "asset:cash place=treasury", "expense:labor")], place="aurora", purpose="aurora-station", party="pilot-1"),
        entry("ice-sale", "sell", 2 * DAY, [
            mv(2600, "cr", "revenue:goods item=ice", "asset:cash place=treasury"), mv(1600, "cr", "asset:stock item=ice place=borealis", "expense:goods item=ice", "allocated"),
            mv(8, "item:ice", "held:free place=borealis", "out:sold")], place="aurora", purpose="borealis-run", party="vega", actor="pilot-2"),
        entry("ice-fuel", "burn", 2 * DAY, [mv(3000, "cr", "asset:cash place=treasury", "expense:fuel lot=ship:lamp-1")], place="aurora", purpose="borealis-run", actor="pilot-2"),
        fly("fly-1", 2, "borealis-run", 5, "pilot-2"), fly("fly-2", 3, "aurora-station", 1, "pilot-1"),
        entry("rest", "idle", 3 * DAY, [mv(7200000, "ms", "time:available", "time:idle")], place="aurora", actor="pilot-3"),
        entry("think", "compute", 3 * DAY, [mv(120000, "tokens", "operator:budget", "operator:spent")], purpose="aurora-station", actor="pilot-1"),
        entry("rumour", "report", 3 * DAY, [mv(3, "metric:friends", "outcome:measured", "outcome:claimed", "asserted")], purpose="aurora-station"),
        count("count-cash", 4, 23800, "cr", "treasury")]
    tree = [purpose("aurora-station", level="initiative", aim="earn", goals=[("guests", 6), ("friends", 2)]),
            purpose("guest-water", "aurora-station", goals=[("guests", 4)]), purpose("borealis-run", "aurora-station", level="order", aim="earn")]
    places = [{"id": "aurora", "parent": "system-1", "kind": "station"}, {"id": "borealis", "parent": "system-1", "kind": "station"},
              {"id": "system-1", "parent": None, "kind": "system"}, {"id": "treasury", "parent": None, "kind": "account"}, {"id": "lane", "parent": None, "kind": "lane"}]
    public = {"subjects": [{"id": "faction:lantern"}, {"id": "player:pilot-2", "actor": "pilot-2"}, {"id": "station:aurora", "place": "aurora"}, {"id": "player:pilot-9", "actor": "pilot-9"}]}
    rules = policy(5 * DAY, places=places, parties=PARTIES + [{"id": "pilot-1", "kind": "member"}], purposes=tree, public=public)
    expect = {
        "status": "provisional",
        "result/net": 2200, "purposes/aurora-station/net": 2200, "purposes/aurora-station/direct": -1000, "purposes/guest-water/net": 5200,
        "purposes/borealis-run/net": -2000, "purposes/borealis-run/revenue": 2600, "purposes/borealis-run/cost": 4600,
        "places/system-1/net": 2200, "places/system-1/direct": 0, "places/aurora/direct": 2200, "places/treasury/holds": 23800,
        "parties/vega/revenue": 2600, "parties/pilot-1/cost": 1000, "outcomes/aurora-station|guests/achieved": 4, "outcomes/aurora-station|guests/direct": 0,
        "outcomes/aurora-station|guests/missing": 2, "outcomes/aurora-station|guests/state": "short", "outcomes/guest-water|guests/state": "reached",
        "outcomes/aurora-station|friends/achieved": None, "outcomes/aurora-station|friends/claimed": 3, "outcomes/aurora-station|friends/state": "unknown",
        "outcomes/aurora-station|guests/cost": 5600, "effort/travelling|ms/amount": 21600000, "effort/idle|ms/amount": 7200000,
        "effort/available|ms/amount": -28800000, "effort/spent|tokens/amount": 120000,
        "hours/pilot-1/travelling": 3600000, "hours/pilot-1/span": 5 * DAY, "hours/pilot-1/notRecorded": 5 * DAY - 3600000,
        "hours/pilot-2/travelling": 5 * 3600000, "hours/pilot-3/idle": 7200000, "hours/pilot-3/recorded": 7200000,
        "verdicts/pays:purpose:borealis-run/answer": "no", "verdicts/pays:purpose:aurora-station/answer": "yes",
        "verdicts/reached:aurora-station:friends/answer": "no", "verdicts/reached:aurora-station:friends/atHigh": "yes",
        "doubts/claimed-result|-|-|aurora-station/material": True,
        "public/credits_earned|faction:lantern/amount": 7800, "public/credits_earned|player:pilot-2/amount": 2600,
        "public/credits_earned|station:aurora/amount": 7800, "public/credits_earned|player:pilot-9/amount": None,
        "notes/related-party|member|-|pilot-1/cost": 1000, "notes/concentration|revenue-by-party|-|guests/amount": 5200}
    return [("", books, rules, expect)]


@case
def gaps():
    books = [
        entry("open", "open", 0, cash(10000) + [mv(6, "item:ore", "in:opening place=quarry", "held:free place=quarry")]),
        entry("told", "serve", DAY, [mv(900, "cr", "revenue:service", "asset:cash place=treasury", "asserted")], place="aurora", party="guests"),
        entry("bare", "serve", DAY, [mv(400, "cr", "revenue:service", "asset:cash place=treasury")], evidence=[], place="aurora", party="guests"),
        entry("seen", "serve", None, [mv(300, "cr", "revenue:service", "asset:cash place=treasury")], seen=2 * DAY, known=2 * DAY, place="aurora", party="guests"),
        entry("nowhen", "pay", None, [mv(250, "cr", "asset:cash place=treasury", "expense:other")], seen=None, known=None, place="aurora"),
        entry("twice-1", "serve", 2 * DAY, [mv(700, "cr", "revenue:service", "asset:cash place=treasury")], evidence=["slip-7"], place="aurora", party="guests"),
        entry("twice-2", "serve", 2 * DAY, [mv(700, "cr", "revenue:service", "asset:cash place=treasury")], evidence=["slip-7"], place="aurora", party="guests"),
        entry("ore-sale", "sell", 3 * DAY, [mv(1200, "cr", "revenue:goods item=ore", "asset:cash place=treasury"), mv(4, "item:ore", "held:free", "out:sold")],
              place="quarry", party="vega"),
        entry("inside", "serve", 3 * DAY, [mv(150, "cr", "revenue:service", "asset:receivable lot=job-1", "agreed")], place="aurora", party="lantern-works"),
        entry("next-week", "serve", 9 * DAY, [mv(50, "cr", "revenue:service", "asset:cash place=treasury")], place="aurora", party="guests")]
    rules = policy(5 * DAY, known=9 * DAY, places=PLACES, parties=PARTIES + [{"id": "lantern-works", "kind": "self"}],
                   quotes=[quote("ore", "quarry", "ask", 500, 40, 4)])
    expect = {
        "status": "provisional",
        "result/net": 4050, "position/cash/closing": 13900, "checks/own-dealings-eliminated/holds": False, "checks/assets-equal-claims/holds": True,
        "notes/clock-missing|effective|-|-/count": 2, "notes/clock-missing|effective|-|-/amount": 550, "notes/clock-missing|admitted|-|-/count": 1,
        "notes/clock-missing|observed|-|-/count": 1, "notes/after-the-period|-|-|-/count": 1,
        "notes/suspected-repeat|-|-|-/count": 1, "notes/asserted|revenue|services|-/amount": 900, "notes/no-evidence|revenue|services|-/amount": 400,
        "notes/policy-gap|place-not-listed|-|-/names/0": "quarry",
        "doubts/no-clock|-|-|-/amount": 300, "doubts/asserted|-|-|-/amount": 900,
        "doubts/no-evidence|-|-|-/amount": 400, "doubts/suspected-repeat|-|-|-/amount": 700, "doubts/unpriced-cost|quarry|ore|-/amount": 4,
        "doubts/uncounted|treasury|-|-/amount": 13900, "resources/ore|quarry/unpriced": 2, "resources/ore|quarry/unpricedOut": 4,
        "notes/unpriced|held|-|ore/amount": 2, "notes/unpriced|used|-|ore/amount": 4,
        "verdicts/earned/value": 4050, "verdicts/earned/high": 4350, "verdicts/earned/low": 4050 - 250 - 900 - 400 - 700 - 2000 - 13900}
    return [("", books, rules, expect)]


def files():
    out = {}
    for name, make in CASES.items():
        for part, books, rules, expect in make():
            stem = f"{name}/{part}." if part else f"{name}/"
            text = lines(books)
            shared = next((path for path, kept in out.items() if path.startswith(f"{name}/") and kept == text), None)
            if shared is None:
                shared = f"{stem}journal.ndjson"
                out[shared] = text
            out[f"{stem}policy.json"] = page(rules)
            out[f"{stem}expect.json"] = page({"journal": shared.split("/")[1], "values": {k: v if v is None or isinstance(v, (bool, str)) else str(v) for k, v in expect.items()}})
    return out


if __name__ == "__main__":
    for path, text in files().items():
        target = HERE / path
        target.parent.mkdir(exist_ok=True)
        target.write_text(text)
    print(json.dumps({"files": len(files()), "cases": len(CASES)}))
