"""Write the hand-worked closes of the Lantern world: python3 examples/close/make.py [--book gaiap]"""

import json
import pathlib
import sys

import booked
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


def ship(number, cost, item="hauler", place="aurora"):
    return [mv(cost, "cr", "equity:opening", f"asset:plant item={item} lot=ship-{number} place={place}"),
            mv(1, f"item:{item}", f"in:opening lot=ship-{number} place={place}", f"held:service lot=ship-{number} place={place}")]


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
        "counts/item:meal|aurora/ageMs": DAY, "values/meal/covered": 6, "values/meal/untested": 0, "values/meal/reachable": 6, "values/meal/proceeds": 8410, "values/meal/impairment": 0,
        "rates/aurora/sold": 6000, "rates/aurora/fee": 200, "rates/aurora/tax": 0, "rates/aurora/atMs": 2 * DAY, "values/meal/bids/0/net": 1450 - 48, "values/meal/charges": 290,
        "values/meal/brings": 8410, "values/meal/travels": 0, "values/meal/atMost": False,
        "public/trades_completed|faction:lantern/amount": 2, "public/exchange_credits_earned|faction:lantern/amount": 6000,
        "public/posted_purchases|faction:lantern/amount": 10000}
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
        "doubts/impairment-indicated|aurora|relic|-/amount": 400, "doubts/impairment-indicated|aurora|relic|-/material": True,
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
    look = count("count-job", 7, 2, "item:ore", "foundry", lot=job)
    closed = [{"revision": 1, "effectiveMs": "0", "admittedMs": "0", "status": "active", "officer": "steward", "authority": "vote-1", "ceiling": "4000"},
              {"revision": 2, "effectiveMs": str(3 * DAY), "admittedMs": str(3 * DAY), "status": "closed", "officer": "steward", "authority": "vote-2", "ceiling": "4000"}]
    rules = policy(7 * DAY, places=PLACES, purposes=[purpose("plates", level="project", aim="make", goals=[("plates", 4)], revisions=closed)])
    expect = {
        "status": "closed",
        "position/work-in-progress/closing": 850, "position/stock/closing": 2650, "position/cash/closing": 4500, "result/net": 0,
        "resources/ore|foundry/closing": 6, "resources/ore|foundry/states/free": 4, "resources/ore|foundry/states/job": 2,
        "resources/ore|foundry/out/spent": 4, "resources/ore|foundry/cost": 1800, "resources/plate|foundry/in/made": 2, "resources/plate|foundry/cost": 850,
        "open/tied-up|work-in-progress|job:plates-7|-/amount": 850, "open/tied-up|work-in-progress|job:plates-7|-/sinceMs": DAY,
        "open/tied-up|stock|job:plates-7|-/amount": 600, "open/tied-up|work-in-progress|job:plates-7|-/idleMs": 0,
        "counts/item:ore|foundry/books": 4, "counts/item:ore|foundry/state": "agrees", "outcomes/plates|plates/setMs": 0, "outcomes/plates|plates/begunMs": DAY,
        "counts/count|foundry|job:plates-7|in-work/state": "agrees", "counts/count|foundry|job:plates-7|in-work/cost": 850 + 600, "open/tied-up|in-job|job:plates-7|-/amount": 2, "open/tied-up|in-job|job:plates-7|-/sinceMs": DAY,
        "cash/operating|work-in-progress/amount": -500, "outcomes/plates|plates/toDate": 2, "outcomes/plates|plates/missing": 2,
        "outcomes/plates|plates/state": "short", "public/items_crafted|faction:lantern/amount": 2}
    unseen = {"status": "provisional", "counts/count|foundry|job:plates-7|in-work/state": "missing", "counts/count|foundry|job:plates-7|in-work/books": 1, "doubts/uncounted|foundry|-|plates|-|job:plates-7/amount": 1,
              "open/tied-up|work-in-progress|job:plates-7|-/idleMs": 5 * DAY - 1, "verdicts/earned/value": 0, "verdicts/earned/low": -850 - 600, "verdicts/solvent/value": 8000, "verdicts/solvent/low": 4500}
    return [("", [*books, look], rules, expect), ("not-seen", books, rules, unseen)]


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
    change = {
        "relation": "next", "measures/sales/change": 12800, "measures/net-result/change": 5000, "measures/stock/change": 100,
        "measures/cash/change": 24000, "measures/net-assets/change": 22700, "checks/parts-sum-to-change/holds": True, "checks/history-unaltered/holds": True,
        **parts("sales", altered=0, restated=0, method=0, started=7000, stopped=0, quantity=3333, place=2667, price=-200),
        **parts("net-result", altered=0, restated=-100, method=-200, started=5000, stopped=0, quantity=1629, mix=-1296, place=2667, price=-200, cost=-1100,
                **{"other:fees": 100, "other:fuel": -1500}),
        **parts("stock", altered=0, restated=0, method=0, started=2000, stopped=0, quantity=-4000, place=0, cost=2100),
        **parts("cash", altered=0, restated=-100, method=0, operating=24100, investing=0, financing=0, unidentified=0, **{"brought-in": 0}),
        **parts("net-assets", altered=0, restated=-100, method=-200, result=23000, contributed=0, distributed=0, unidentified=0, **{"brought-in": 0}),
        "margin/water/from": 10000, "margin/water/to": 14400, "margin/water/quantity": 3333, "margin/water/place": 2667, "margin/water/price": -800,
        "margin/water/cost": -800, "margin/plate/quantity": -3000, "margin/plate/price": 600, "margin/plate/cost": -300, "margin/relic/started": 5000,
        "sales/water/quantity": 8333, "sales/plate/quantity": -5000, "stock/water/quantity": -10000, "stock/water/cost": 1200, "stock/plate/quantity": 6000,
        "stock/plate/cost": 900, "lines/performance|depreciation/method": 200, "lines/performance|fees/restated": 100}
    return [("week-1", books, first, one), ("week-2", books, second, two), ("compare", ("week-1", "week-2"), None, change)]


def parts(measure, **amounts):
    return {f"measures/{measure}/parts/{name}/amount": amount for name, amount in amounts.items()}


@case
def better_week():
    def sale(key, day, place, units, price):
        return entry(key, "sell", day * DAY, [
            mv(units * price, "cr", "revenue:goods item=water", "asset:cash place=treasury"),
            mv(units * 100, "cr", "asset:stock item=water", "expense:goods item=water", "allocated"),
            mv(units, "item:water", "held:free", "out:sold")], place=place, party="guests")

    books = [
        entry("open", "open", 0, cash(5000) + stock("water", 30, 3000, "aurora") + stock("water", 20, 2000, "borealis")),
        sale("w1-aurora", 1, "aurora", 10, 500), sale("w1-borealis", 2, "borealis", 10, 680),
        entry("w1-rest", "sell", 2 * DAY, [mv(200, "cr", "revenue:goods item=water", "asset:cash place=treasury")], known=8 * DAY, place="borealis", party="guests"),
        sale("w2-aurora", 9, "aurora", 18, 550), sale("w2-borealis", 10, "borealis", 6, 800),
        entry("w3-water", "buy", 15 * DAY, [mv(1000, "cr", "asset:cash place=treasury", "asset:stock item=water"), mv(10, "item:water", "in:bought", "held:free")], place="aurora", party="kestrel"),
        sale("w3-aurora", 20, "aurora", 12, 600)]
    first = policy(7 * DAY, places=PLACES, parties=PARTIES)
    second = policy(14 * DAY, start=7 * DAY, places=PLACES, parties=PARTIES, prior=first["period"])
    one = {"performance/sales/amount": 11800, "result/net": 9800, "position/cash/closing": 16800}
    two = {"performance/sales/amount": 14700, "performance/sales/prior/then": 11800, "performance/sales/prior/now": 12000, "result/net": 12300,
           "equity/corrections/amount": 200, "position/cash/opening": 17000, "position/cash/closing": 31700}
    change = {
        "measures/sales/from": 11800, "measures/sales/to": 14700,
        **parts("sales", altered=0, restated=200, method=0, started=0, stopped=0, quantity=2400, place=-1200, price=1500),
        **parts("net-result", altered=0, restated=200, method=0, started=0, stopped=0, quantity=2000, mix=0, place=-1200, price=1500, cost=0)}
    alone, later = (policy(28 * DAY, start=14 * DAY, places=PLACES, parties=PARTIES, prior=prior) for prior in (None, first["period"]))
    three = {"performance/sales/amount": 7200, "position/cash/opening": 31700, "position/cash/closing": 37900}
    lengths = {"a/spanMs": 7 * DAY, "b/spanMs": 14 * DAY, "measures/sales/from": 11800, "measures/sales/to": 7200, "measures/sales/change": -4600}
    apart = {"relation": "loose", **lengths, **parts("sales", altered=None, restated=None, method=None, started=0, stopped=0, quantity=-8 * 590, place=12 * (500 - 590), price=12 * 100)}
    linked = {"relation": "later", **lengths, **parts("sales", altered=0, restated=200, method=0, started=0, stopped=0, quantity=-8 * 600, place=12 * (500 - 600), price=12 * 100)}
    return [("week-1", books, first, one), ("week-2", books, second, two), ("compare", ("week-1", "week-2"), None, change), ("fortnight", books, alone, three),
            ("fortnight-later", books, later, {**three, "performance/sales/prior/now": 12000}), ("compare-apart", ("week-1", "fortnight"), None, apart),
            ("compare-later", ("week-1", "fortnight-later"), None, linked)]


@case
def month():
    def simple(key, kind, day, amount, source, target, **dims):
        return entry(key, kind, day * DAY, [mv(amount, "cr", source, target)], **{"place": "aurora", **dims})

    purse, grant, fuel = "asset:cash place=treasury", "revenue:grant", "expense:fuel lot=ship:lamp-1"
    books = [
        entry("open", "open", 0, cash(20000)),
        simple("grant-1", "grant", 3, 1000, grant, purse, party="vega"), simple("fuel-1", "burn", 4, 500, purse, fuel),
        simple("theft-2", "lose", 10, 300, purse, "expense:loss"), simple("pump-2", "repair", 11, 200, purse, "expense:upkeep"),
        simple("grant-3", "grant", 17, 1000, grant, purse, party="vega"), simple("fuel-3", "burn", 18, 700, purse, fuel),
        simple("order-4", "order", 22, 15000, purse, "asset:advance", lot="order-1", party="kestrel"), simple("fuel-4", "burn", 23, 800, purse, fuel),
        simple("grant-4", "grant", 24, 1000, grant, purse, party="vega"),
        simple("back-4", "cancel", 25, 15000, "asset:advance", purse, lot="order-1", party="kestrel"),
        simple("visit-4", "serve", 26, 6000, "revenue:service", purse, party="guests"), simple("pump-4", "repair", 27, 400, purse, "expense:upkeep"),
        count("count-cash", 28, 26100, "cr", "treasury")]
    rules = policy(28 * DAY, start=21 * DAY, materiality="200", places=PLACES, parties=PARTIES)
    expect = {
        "status": "closed",
        "performance/grants/repeats": True, "performance/grants/repeatsBy": "history", "performance/grants/before/0": 1000, "performance/grants/before/1": 0,
        "performance/grants/before/2": 1000, "performance/services/repeats": False, "performance/services/before/2": 0, "performance/fuel/repeats": True,
        "performance/fuel/before/0": 500, "performance/fuel/before/2": 700, "performance/casualties/amount": None,
        "performance/upkeep/before/0": 0, "performance/upkeep/before/1": 200, "performance/upkeep/before/2": 0, "performance/upkeep/repeats": False,
        "result/net": 5800, "result/repeatable": 200, "result/once": 5600, "verdicts/repeats/value": 200, "verdicts/repeats/answer": "yes",
        "position/cash/opening": 20300, "position/cash/closing": 26100, "liquidity/lowest/amount": 4500, "liquidity/lowest/atMs": 23 * DAY,
        "funds/free|treasury|-/lowest/amount": 4500, "cash/operating|advances/amount": 0, "cash/operating|advances/in": 15000, "cash/operating|advances/out": 15000}
    return [("", books, rules, expect)]


@case
def mixed_parcel():
    books = [
        entry("open", "open", 0, cash(10000)),
        entry("buy", "buy", DAY, [mv(2000, "cr", "asset:cash place=treasury", "asset:stock item=relic"), mv(10, "item:relic", "in:bought", "held:free")],
              place="aurora", party="vega"),
        entry("salvage", "salvage", 2 * DAY, [mv(5, "item:relic", "in:salvaged", "held:free"), mv(5, "unpriced:relic", "in:salvaged", "held:free")],
              place="aurora", actor="pilot-1"),
        entry("sell", "sell", 3 * DAY, [
            mv(900, "cr", "revenue:goods item=relic", "asset:cash place=treasury"), mv(400, "cr", "asset:stock item=relic", "expense:goods item=relic", "allocated"),
            mv(3, "item:relic", "held:free", "out:sold"), mv(1, "unpriced:relic", "held:free", "out:sold")], place="aurora", party="vega"),
        count("count-cash", 4, 8900, "cr", "treasury"), count("count-relic", 4, 12, "item:relic", "aurora")]
    rules = policy(4 * DAY, materiality="1000", places=PLACES, parties=PARTIES, uses=[{"item": "relic", "place": None, "designation": "sale"}],
                   quotes=[quote("relic", "aurora", "ask", 250, 9, 4), quote("relic", "aurora", "bid", 300, 20, 4)])
    expect = {
        "status": "closed", "result/net": 500,
        "resources/relic|aurora/in/bought": 10, "resources/relic|aurora/in/salvaged": 5, "resources/relic|aurora/out/sold": 3, "resources/relic|aurora/closing": 12,
        "resources/relic|aurora/cost": 1600, "resources/relic|aurora/released": 400, "resources/relic|aurora/unpriced": 4, "resources/relic|aurora/unpricedOut": 1,
        "doubts/unpriced-cost|aurora|relic|-|-/amount": 1, "doubts/unpriced-cost|aurora|relic|-|-/worth": 250, "doubts/unpriced-cost|aurora|relic|-|-/material": False,
        "verdicts/earned/low": 250, "verdicts/earned/high": 500, "notes/unpriced|held|-|relic/amount": 4, "notes/unpriced|held|-|relic/of": 12,
        "notes/unpriced|used|-|relic/amount": 1, "values/relic/covered": 12, "values/relic/impairment": 0, "values/relic/proceeds": 3600}
    return [("", books, rules, expect)]


@case
def one_pool():
    books = [
        entry("open", "open", 0, cash(1000) + [mv(6000, "cr", "equity:opening", "asset:stock item=plate"),
              mv(10, "item:plate", "in:opening place=aurora", "held:free place=aurora"), mv(30, "item:plate", "in:opening place=borealis", "held:free place=borealis")]),
        count("count-cash", 2, 1000, "cr", "treasury"), count("count-plate", 2, 30, "item:plate", "borealis")]
    rules = policy(2 * DAY, pools="entity", materiality="5000", places=PLACES,
                   uses=[{"item": "plate", "place": "aurora", "designation": "supply"}, {"item": "plate", "place": None, "designation": "sale"}],
                   quotes=[quote("plate", "borealis", "bid", 140, 20, 2)])
    expect = {
        "status": "provisional",
        "resources/plate|aurora/closing": 10, "resources/plate|aurora/cost": 0, "resources/plate|aurora/unpriced": 0, "resources/plate|-/cost": 6000, "resources/plate|-/closing": 0,
        "values/plate/units": 40, "values/plate/cost": 6000, "values/plate/forSale": 30, "values/plate/forSaleCost": 4500, "values/plate/covered": 20,
        "values/plate/forUse": 10, "values/plate/forUseCost": 1500, "values/plate/supply/0/used": 0, "values/plate/untested": 20, "values/plate/untestedCost": 3000,
        "values/plate/impairment": 200, "doubts/uncounted|aurora|plate/amount": 10, "doubts/uncounted|aurora|plate/worth": 1500,
        "doubts/uncounted|aurora|plate/why": "turns", "verdicts/earned/value": 0, "verdicts/earned/low": -1700, "verdicts/in-stock:plate:aurora/atLow": "no"}
    return [("", books, rules, expect)]


@case
def promises():
    purse = "asset:cash place=treasury"
    books = [
        entry("open", "open", 0, cash(50000)),
        entry("lend", "lend", DAY, [mv(8000, "cr", purse, "asset:lent"), mv(9 * DAY, "clock", "memo:contra", "memo:due")], lot="loan-9", party="vega"),
        entry("done", "serve", 2 * DAY, [mv(3000, "cr", "revenue:service", "asset:receivable", "agreed")], place="aurora", lot="job-3", party="vega"),
        entry("order", "order", 3 * DAY, [mv(2000, "cr", purse, "asset:advance")], lot="order-7", party="kestrel"),
        entry("done-more", "serve", 4 * DAY, [mv(1500, "cr", "revenue:service", "asset:receivable", "agreed")], place="aurora", lot="job-3", party="vega"),
        entry("build", "build", 4 * DAY, [mv(4000, "cr", purse, "asset:wip"), mv(1, "count", "memo:contra", "memo:open:build")], place="aurora", lot="build-2", purpose="dock"),
        entry("forward", "promise", 5 * DAY, [mv(900, "cr", "memo:contra", "memo:promised", "agreed")], lot="sale-5", party="vega"),
        entry("claim", "claim", 5 * DAY, [mv(2500, "cr", "memo:contra", "memo:claimed", "agreed")], lot="ship:lamp-1", party="kestrel"),
        entry("parts", "buy", 6 * DAY, [mv(1200, "cr", "liability:payable", "expense:supplies", "agreed"), mv(12 * DAY, "clock", "memo:contra", "memo:due")],
              place="aurora", lot="supplies-2", party="kestrel"),
        entry("doubtful", "judge", 12 * DAY, [mv(500, "cr", "asset:allowance", "expense:credit", "estimated")], place="aurora", lot="order-7", party="kestrel"),
        entry("part-paid", "receive", 15 * DAY, [mv(1000, "cr", "asset:receivable", purse)], lot="job-3", party="vega"),
        entry("bid", "bid", 19 * DAY, [mv(700, "cr", purse, "asset:restricted place=treasury")], lot="bid-1", party="vega"),
        count("count-cash", 20, 36300, "cr", "treasury")]
    rules = policy(20 * DAY, start=10 * DAY, places=PLACES, parties=PARTIES, purposes=[purpose("dock", level="project", aim="build")])
    ours, still = "open/owed-to-us|", "doubts/sits-still|"
    expect = {
        "status": "provisional", "result/net": -500, "equity/opening/amount": 53300, "equity/closing/amount": 52800,
        ours + "loans|loan-9|vega/amount": 8000, ours + "loans|loan-9|vega/sinceMs": DAY, ours + "loans|loan-9|vega/dueMs": 9 * DAY,
        ours + "loans|loan-9|vega/idleMs": 11 * DAY, ours + "loans|loan-9|vega/past": True,
        ours + "receivables|job-3|vega/amount": 3500, "ageing/owed-to-us|receivables|cr/ages/month": 3500, ours + "receivables|job-3|vega/sinceMs": 2 * DAY, ours + "receivables|job-3|vega/evidenceMs": 2 * DAY,
        ours + "receivables|job-3|vega/idleMs": 18 * DAY, ours + "receivables|job-3|vega/past": True, ours + "receivables|job-3|vega/pastAmount": 3500,
        ours + "advances|order-7|kestrel/evidenceMs": 3 * DAY, ours + "advances|order-7|kestrel/idleMs": 17 * DAY, ours + "advances|order-7|kestrel/past": True,
        "open/allowance|receivables|order-7|kestrel/amount": 500, "open/tied-up|restricted|bid-1|vega/past": False,
        "open/tied-up|work-in-progress|build-2|-/idleMs": 16 * DAY, "open/tied-up|work-in-progress|build-2|-/past": True,
        "open/promised-to-deliver|promised|sale-5|vega/amount": 900, "open/promised-to-deliver|promised|sale-5|vega/past": False,
        "open/claimed|claimed|ship:lamp-1|kestrel/past": True, "open/owed-by-us|payables|supplies-2|kestrel/dueMs": 12 * DAY,
        "open/owed-by-us|payables|supplies-2|kestrel/idleMs": 8 * DAY, "open/owed-by-us|payables|supplies-2|kestrel/past": False,
        "open/work|open-work|build-2|-/amount": 1, "open/work|open-work|build-2|-/past": True, "ageing/owed-to-us|loans|cr/ages/month": 8000, "ageing/owed-to-us|loans|cr/past": 8000,
        "notes/sits-still|owed-to-us|loans/amount": 8000, "notes/sits-still|owed-to-us|receivables/amount": 3500, "notes/sits-still|owed-to-us|advances/amount": 2000, "notes/sits-still|tied-up|work-in-progress/amount": 4000,
        "notes/sits-still|claimed|claimed/amount": 2500, "notes/commitments|to-deliver|-|memo:promised/amount": 900, "notes/insurance-claims|asked-for/amount": 2500,
        still + "-|-|-|vega|loan-9/amount": 8000, still + "-|-|-|vega|job-3/amount": 3500, still + "-|-|-|kestrel/amount": 1500, still + "aurora|-|dock|-/amount": 4000,
        still + "-|-|-|vega|loan-9/why": "sum", still + "-|-|-|vega|loan-9/over/0": "kind:sits-still", still + "-|-|-|kestrel/material": True,
        "verdicts/earned/low": -500 - 3500 - 1500 - 8000 - 4000 - 700, "verdicts/earned/firm": True, "counts/cr|treasury|bid-1|set-aside/cost": 700, "counts/count|aurora|build-2|in-work/cost": 4000}
    return [("", books, rules, expect)]


@case
def dues():
    purse, week, empire = "asset:cash place=treasury", 7, {"party": "empire"}
    fall = lambda day: mv(day * DAY, "clock", "memo:contra", "memo:due", "agreed")
    books = [
        entry("open", "open", 0, cash(100000) + stock("fuel", 20, 2000, "aurora") + stock("ice", 4, 1200, "aurora")
              + [mv(2500, "cr", "liability:tax lot=tax-0 party=empire", "equity:opening"), mv(3 * DAY, "clock", "memo:contra lot=tax-0", "memo:due lot=tax-0 party=empire", "agreed"),
                 mv(1500, "cr", "memo:contra lot=guarantee-1", "memo:exposed lot=guarantee-1 party=vega", "agreed")]),
        entry("rent", "serve", DAY, [mv(40000, "cr", "revenue:service", purse)], place="aurora", purpose="aurora-station", actor="pilot-1", party="guests"),
        entry("stay", "deposit", DAY, [mv(6000, "cr", "liability:deposit", purse)], lot="stay-1", party="guests"),
        entry("upkeep", "pay", 2 * DAY, [mv(2000, "cr", purse, "expense:upkeep")], place="aurora", purpose="aurora-station"),
        entry("customs", "pay", 3 * DAY, [mv(3000, "cr", purse, "expense:penalty"), mv(1200, "cr", "asset:stock item=ice", "expense:loss:seizure item=ice", "allocated"),
                                          mv(4, "item:ice", "held:free", "out:lost")], place="aurora", **empire),
        entry("tax-0-paid", "pay", 3 * DAY, [mv(2500, "cr", purse, "liability:tax")], lot="tax-0", **empire),
        entry("ally-fuel", "receive", 3 * DAY, [mv(5, "item:fuel", "in:given", "held:free"), mv(5, "unpriced:fuel", "in:given", "held:free")], place="aurora", party="kestrel"),
        entry("stay-over", "pay", 4 * DAY, [mv(2000, "cr", purse, "liability:deposit")], lot="stay-1", party="guests"),
        entry("station-tax", "pay", 5 * DAY, [mv(700, "cr", purse, "expense:tax")], place="aurora", **empire),
        entry("for-the-dock", "agree", 5 * DAY, [mv(800, "cr", "expense:upkeep purpose=aurora-station", "expense:upkeep purpose=dock", "agreed")], place="aurora"),
        entry("fuel-gone", "count", 5 * DAY, [mv(1, "count", "memo:contra", "memo:counted"), mv(24, "item:fuel", "memo:contra", "memo:counted"),
                                              mv(1, "item:fuel", "held:free", "out:missing", "unexplained"), mv(80, "cr", "asset:stock", "equity:unidentified", "unexplained")], place="aurora", item="fuel"),
        entry("never-found", "judge", 6 * DAY, [mv(80, "cr", "equity:unidentified", "expense:shrinkage", "estimated", "fuel-gone:3"), mv(1, "item:fuel", "out:missing", "out:lost", "estimated")],
              place="aurora", item="fuel"),
        entry("kestrel-stops-paying", "judge", 6 * DAY, [mv(1500, "cr", "liability:provision", "expense:credit", "agreed"), mv(1500, "cr", "memo:exposed", "memo:contra", "agreed")],
              place="aurora", lot="guarantee-1", party="vega"),
        entry("tax-1-so-far", "charge", week * DAY, [mv(3000, "cr", "liability:tax", "expense:tax", "estimated"), fall(10)], lot="tax-1", **empire),
        count("count-cash", week, 135800, "cr", "treasury"), count("count-fuel", week, 24, "item:fuel", "aurora", before=24)]
    rules = policy(week * DAY, places=PLACES, parties=PARTIES + [{"id": "empire", "kind": "authority"}],
                   purposes=[purpose("aurora-station", level="initiative", aim="earn"), purpose("dock", level="project", aim="build")])
    expect = {
        "status": "closed", "result/net": 40000 - 2000 - 3000 - 1200 - 3700 - 80 - 1500, "result/repeatable": 32800, "result/once": -4280, "result/groups/9/amount": -3700, "result/groups/3/amount": -6500,
        "position/cash/closing": 135800, "position/stock/closing": 1920, "position/deposits/closing": 4000, "position/tax-due/opening": 2500, "position/tax-due/closing": 3000,
        "position/provisions/closing": 1500, "equity/opening/amount": 100700, "equity/result/amount": 28520, "equity/closing/amount": 129220, "equity/unidentified/amount": 0,
        "performance/tax/amount": 3700, "performance/tax/group": "tax", "performance/penalties/amount": 3000, "performance/penalties/repeats": False, "performance/casualties/amount": 1200,
        "performance/shrinkage/amount": 80, "performance/uncollectible/amount": 1500, "cash/operating|tax/amount": -700, "cash/operating|tax-due/amount": -2500, "cash/operating|penalties/out": 3000,
        "cash/financing|deposits/in": 6000, "cash/financing|deposits/out": 2000, "cash/financing|deposits/amount": 4000, "liquidity/operating": 31800, "liquidity/financing": 4000,
        "notes/tax|-|tax/amount": 3700, "notes/tax|-|tax/of": 32220, "notes/tax|-|tax/bookResult": 32220, "notes/tax|-|tax/taxable": None, "notes/tax|-|tax/paidDirect": 700,
        "notes/tax|-|tax/dueOpening": 2500, "notes/tax|-|tax/dueClosing": 3000, "notes/estimated|expense|tax/amount": 3000, "notes/estimated|expense|tax/of": 3700,
        "notes/deposits|-|deposits/amount": 4000, "notes/deposits|-|deposits/of": 135800, "notes/deposits|-|deposits/count": 1,
        "notes/help|-|-|kestrel/amount": 5, "notes/help|-|-|kestrel/unit": "item:fuel", "notes/help|-|-|kestrel/count": 1, "notes/other-purpose/amount": 800, "notes/other-purpose/count": 1,
        "notes/falls-due|not-yet-due/amount": 3000, "notes/falls-due|not-yet-due/count": 1, "notes/falls-due|no-date/amount": 5500, "notes/falls-due|no-date/count": 2, "notes/falls-due|past-due/amount": None,
        "notes/unidentified|out/arisen": 80, "notes/unidentified|out/identified": 80, "notes/unidentified|out/amount": 0, "notes/unexplained-goods|out|-|fuel/explained": 1,
        "notes/related-party|authority|-|empire/cost": 7900, "notes/related-party|authority|-|empire/owedByUs": 3000, "notes/exposure|at-most/amount": None,
        "resources/fuel|aurora/in/given": 5, "resources/fuel|aurora/out/lost": 1, "resources/fuel|aurora/out/missing": 0, "resources/fuel|aurora/closing": 24, "resources/fuel|aurora/cost": 1920,
        "resources/fuel|aurora/unpriced": 5, "resources/fuel|aurora/difference": 0, "resources/ice|aurora/out/lost": 4, "resources/ice|aurora/closing": 0,
        "purposes/aurora-station/net": 38800, "purposes/dock/net": -800, "parties/empire/cost": 7900, "parties/guests/owedByUs": 4000,
        "ageing/owed-by-us|deposits|cr/ages/week": 4000, "ageing/owed-by-us|tax-due|cr/ages/day": 3000, "ageing/owed-by-us|provisions|cr/ages/three-days": 1500,
        "lists/free-help/says": "listed", "lists/tax-and-penalties/says": "listed", "verdicts/pays-debts/value": 135800 - 8500, "verdicts/pays:purpose:aurora-station/value": 38800}
    return [("", books, rules, expect)]


@case
def seen_and_not_said():
    books = [entry("open", "open", 0, cash(10000)),
             entry("raid", "lose", 6 * DAY, [mv(4000, "cr", "asset:cash place=treasury", "expense:loss")], seen=8 * DAY, known=10 * DAY),
             entry("fuel", "pay", 5 * DAY, [mv(300, "cr", "asset:cash place=treasury", "expense:fuel")], seen=12 * DAY, known=12 * DAY),
             count("count-cash", 14, 5700, "cr", "treasury")]
    weeks = [{"fromMs": str(first * DAY), "toMs": str((first + 7) * DAY), "knownByMs": str((first + 9) * DAY)} for first in (0, 7)]
    rules = policy(0, places=PLACES, parties=PARTIES)
    first = {"result/net": 0, "notes/known-later|-/count": 3, "notes/seen-and-not-said|-/amount": None}
    second = {"result/net": 0, "equity/corrections/amount": -4300, "notes/correction|equity|result/amount": -4300, "notes/correction|expense|casualties/amount": 4000,
              "notes/seen-and-not-said|-/amount": 4000, "notes/seen-and-not-said|-/count": 1, "notes/seen-and-not-said|-/leadMs": DAY, "notes/seen-and-not-said|-/entries/0": "raid",
              "result/prior/then/net": 0, "result/prior/now/net": -4300}
    return [("week-1", books, {**rules, "period": weeks[0]}, first), ("week-2", books, {**rules, "period": weeks[1], "prior": weeks[0]}, second)]


@case
def both_ways():
    buys = lambda key, day, item, units, price, party, **more: entry(key, "buy", day * DAY, [mv(units * price, "cr", "asset:cash place=treasury", f"asset:stock item={item}"),
                                                                      mv(units, f"item:{item}", "in:bought", "held:free")], place="aurora", party=party, **more)
    books = [
        entry("open", "open", 0, cash(100000) + stock("plate", 10, 10000, "aurora")),
        entry("sold", "sell", DAY, [mv(20000, "cr", "revenue:goods item=plate", "asset:cash place=treasury"), mv(10000, "cr", "asset:stock item=plate", "expense:goods item=plate", "allocated"),
              mv(10, "item:plate", "held:free", "out:sold")], place="aurora", party="vega"),
        buys("crates", 2, "crate", 10, 2000, "vega"), buys("ore", 3, "ore", 5, 100, "kestrel"),
        entry("tow", "pay", 4 * DAY, [mv(700, "cr", "liability:payable", "expense:freight", "agreed")], place="aurora", party="vega"),
        entry("meal", "serve", 5 * DAY, [mv(900, "cr", "revenue:service", "asset:cash place=treasury"), mv(500, "cr", "asset:stock item=ore", "expense:supplies item=ore", "allocated"),
              mv(5, "item:ore", "held:free", "out:used")], place="aurora", party="guests"),
        count("count-cash", 7, 100400, "cr", "treasury")]
    rules = policy(7 * DAY, places=PLACES, parties=PARTIES, quotes=[quote("plate", "aurora", "bid", 1100, 20, 7), quote("crate", "aurora", "ask", 900, 20, 7)])
    vega = "notes/both-ways|independent|-|vega/"
    expect = {"result/net": 9700, vega + "sold": 20000, vega + "bought": 20700, vega + "amount": 20000, vega + "count": 3, vega + "goods/0/item": "crate", vega + "goods/0/bought": 10,
              vega + "goods/0/ask": 900, vega + "goods/1/item": "plate", vega + "goods/1/sold": 10, vega + "goods/1/bid": 1100, "notes/both-ways|independent|-|kestrel/amount": None,
              "notes/both-ways|autonomous|-|guests/amount": None, "lists/friends/says": "listed"}
    return [("", books, rules, expect)]


@case
def public_bridge():
    purse, hour = "asset:cash place=treasury", 3600000

    def sold(key, day, units, price, cost, **more):
        return entry(key, "sell", day * DAY, [mv(price, "cr", "revenue:goods item=plate", purse), mv(cost, "cr", "asset:stock item=plate lot=-", "expense:goods item=plate", "allocated"),
                                              mv(units, "item:plate", "held:free lot=-", "out:sold lot=-")], place="aurora", party="vega", actor="pilot-1", **more)

    def lost(key, day, lot, item, cost, cause):
        return entry(key, "lose", day * DAY, [mv(1, f"item:{item}", f"held:service lot={lot}", "out:lost"), mv(cost, "cr", f"asset:plant lot={lot}", f"expense:loss:{cause}")], place="aurora", actor="pilot-2")

    fleet = (("ship-1", "lamp", 8000), ("ship:lamp-2", "lamp", 6000), ("ship:lamp-3", "lamp", 500), ("hall-1", "hall", 4000), ("hall-2", "hall", 3000))
    books = [
        entry("open", "open", 0, cash(100000) + [m for lot, item, cost in fleet for m in (
            mv(cost, "cr", "equity:opening", f"asset:plant lot={lot} place=aurora"), mv(1, f"item:{item}", "in:opening place=aurora", f"held:service lot={lot} place=aurora"))]),
        entry("plates", "buy", DAY, [mv(10500, "cr", purse, "asset:stock item=plate"), mv(10, "item:plate", "in:bought", "held:free")], place="aurora", party="kestrel", actor="pilot-2"),
        entry("offer", "begin", DAY, [mv(1, "count", "memo:contra", "memo:open:ask")], place="aurora", lot="ask-1"),
        sold("own-order", 2, 5, 6000, 5250), sold("group-order", 2, 2, 3000, 2100, lot="ask-1"), sold("swap-out", 3, 2, 2000, 2100),
        entry("offer-filled", "close", 3 * DAY, [mv(1, "count", "memo:open:ask", "memo:contra")], place="aurora", lot="ask-1"),
        entry("swap-back", "buy", 4 * DAY, [mv(2100, "cr", "expense:goods item=plate", "asset:stock item=plate", "allocated"), mv(2, "item:plate", "out:sold", "held:free"),
              mv(2000, "cr", purse, "revenue:goods item=plate"), mv(100, "cr", purse, "expense:other")], place="aurora", party="vega", actor="pilot-1"),
        entry("dig", "mine", 2 * DAY, [mv(30, "item:ore", "in:mined", "held:free")], place="borealis", actor="pilot-2"),
        entry("bench", "make", 3 * DAY, [mv(6, "item:flask", "in:made", "held:free")], place="aurora", actor="pilot-1"),
        entry("tank", "build", 3 * DAY, [mv(1, "item:tank", "in:made", "held:service lot=tank-1")], place="aurora", actor="pilot-1"),
        entry("errand", "earn", 4 * DAY, [mv(900, "cr", "revenue:service:mission", purse)], place="aurora", party="guests", actor="pilot-1"),
        entry("visit", "earn", 4 * DAY, [mv(1200, "cr", "revenue:service:guests", purse)], place="aurora", party="guests"),
        entry("hall-sold", "sell", 5 * DAY, [mv(1, "item:hall", "held:service lot=hall-2", "out:sold"), mv(3000, "cr", "asset:plant lot=hall-2", purse), mv(2000, "cr", "revenue:gain lot=hall-2", purse)],
              place="aurora", party="vega"),
        lost("shot", 5, "ship-1", "lamp", 8000, "raid"), lost("customs", 5, "ship:lamp-2", "lamp", 6000, "seizure"), lost("rust", 6, "ship:lamp-3", "lamp", 500, "decay"),
        lost("left", 6, "hall-1", "hall", 4000, "given-up"),
        *[entry(f"log-{pilot}-{act}", "log", 7 * DAY, [mv(hours * hour, "ms", "time:available", f"time:{act}")], actor=pilot)
          for pilot, act, hours in (("pilot-1", "work", 40), ("pilot-1", "offline", 128), ("pilot-2", "travel", 10))]]
    said = {"faction:lantern": {"exchange_credits_earned": {"by-faction-orders": -3000, "away-from-exchanges": 0, "between-members": 1200, "own-account": 800},
                                "other_income": {"own-account": 0, "wrecks-sold": 300}, "items_crafted": {"by-facilities": -4, "own-account": 0}, "ships_lost": {"own-account": 0}},
            "player:pilot-2": {"posted_purchases": {"away-from-exchanges": 0, "between-members": 0, "own-account": 0, "tax-and-fee": -500}, "ore_mined": {"own-account": 5}}}
    rows = [{"subject": subject, "metric": metric, "why": why, "amount": str(amount)} for subject, table in said.items() for metric, whys in table.items() for why, amount in whys.items()]
    rules = policy(7 * DAY, places=PLACES, parties=PARTIES + [{"id": f"pilot-{i}", "kind": "member"} for i in (1, 2)],
                   public={"subjects": [{"id": "faction:lantern"}] + [{"id": f"player:pilot-{i}", "actor": f"pilot-{i}"} for i in (1, 2)], "ships": ["lamp"], "bridge": rows})
    group, one, two = (lambda metric, name=name: f"public/{metric}|{name}/" for name in ("faction:lantern", "player:pilot-1", "player:pilot-2"))
    sales, other, everything = group("exchange_credits_earned"), group("other_income"), group("credits_earned")
    expect = {
        "performance/sales/amount": 9000, sales + "line": 9000, sales + "bridge/0/why": "taken-back", sales + "bridge/0/amount": 2000, sales + "bridge/0/stated": False,
        sales + "bridge/0/entries/0": "swap-back", sales + "bridge/1/why": "away-from-exchanges", sales + "bridge/1/amount": 0, sales + "bridge/1/stated": True,
        sales + "bridge/2/why": "between-members", sales + "bridge/2/amount": 1200, sales + "bridge/3/why": "by-faction-orders", sales + "bridge/3/amount": -3000,
        sales + "bridge/4/why": "own-account", sales + "bridge/4/amount": 800, sales + "amount": 10000, sales + "mustShow": 10000,
        group("posted_sales") + "amount": 11000, group("posted_sales") + "mustShow": None, group("posted_sales") + "notRecorded/0": "away-from-exchanges",
        other + "line": 2100, other + "bridge/0/why": "other-services", other + "bridge/0/amount": -1200, other + "bridge/1/why": "assets-sold", other + "bridge/1/amount": 5000,
        other + "amount": 6200, other + "mustShow": 6200, everything + "line": 11100, everything + "amount": 16900, everything + "mustShow": None,
        group("items_crafted") + "line": 7, group("items_crafted") + "bridge/0/amount": -1, group("items_crafted") + "mustShow": 2,
        group("missions_completed") + "amount": 1, group("missions_completed") + "mustShow": None, group("ore_mined") + "amount": 30, group("ore_mined") + "mustShow": None,
        group("ships_lost") + "line": 3, group("ships_lost") + "amount": 2, group("ships_lost") + "mustShow": 2, group("ships_lost") + "bridge/0/entries/0": "customs",
        group("battle_losses") + "amount": 1, group("battle_losses") + "mustShow": None, group("battle_losses") + "notRecorded/0": "own-account",
        group("time_played") + "amount": 180000, group("time_played") + "mustShow": None, group("time_played") + "notRecorded/0": "hours-not-recorded",
        group("trades_completed") + "line": 4, group("trades_completed") + "bridge/0/amount": 1, group("trades_completed") + "bridge/1/amount": -1, group("trades_completed") + "amount": 4,
        group("posted_purchases") + "line": 10500, group("posted_purchases") + "bridge/0/why": "bought-back", group("posted_purchases") + "amount": 12600,
        one("exchange_credits_earned") + "amount": 11000, one("time_played") + "amount": 144000, one("time_played") + "mustShow": 144000, one("ships_lost") + "amount": 0,
        two("posted_purchases") + "line": 10500, two("posted_purchases") + "bridge/3/amount": -500, two("posted_purchases") + "mustShow": 10000, two("exchange_credits_earned") + "line": 0,
        two("ore_mined") + "mustShow": 35, two("time_played") + "amount": 36000, two("time_played") + "mustShow": None, two("ships_lost") + "amount": 2,
        "position/cash/closing": 105500, "resources/plate|aurora/closing": 3, "position/stock/closing": 3150}
    return [("", books, rules, expect)]


@case
def independent_price():
    purse = "asset:cash place=treasury"

    def shop(name, item, units, cost, price, party, blank=0):
        moves = [mv(price, "cr", f"revenue:goods item={item}", purse), mv(units, f"item:{item}", "held:free", "out:sold")]
        moves += [mv(cost, "cr", f"asset:stock item={item}", f"expense:goods item={item}", "allocated")] if cost else []
        moves += [mv(blank, f"unpriced:{item}", "held:free", "out:sold")] if blank else []
        return entry(f"sold-{item}", "sell", 3 * DAY, moves, place="aurora", party=party, purpose=name)

    def found(item, units):
        return [mv(units, f"{kind}:{item}", "in:opening place=aurora", "held:free place=aurora") for kind in ("item", "unpriced")]

    books = [
        entry("open", "open", 0, cash(100000) + [m for item, units, cost in (("water", 1, 4000), ("ice", 1, 4000), ("gas", 1, 4000), ("flask", 1, 4000), ("plate", 3, 3000), ("wire", 1, 2000))
                                                 for m in stock(item, units, cost, "aurora")] + found("crate", 1) + found("box", 1) + found("crystal", 10)),
        entry("lamps", "make", 2 * DAY, [mv(2000, "cr", "asset:stock item=wire lot=-", "asset:wip", "allocated"), mv(1, "item:wire", "held:free lot=-", "out:spent"),
              mv(10, "item:crystal", "held:free lot=-", "out:spent"), mv(10, "unpriced:crystal", "held:free lot=-", "out:spent"), mv(2000, "cr", "asset:wip", "asset:stock item=lamp lot=-", "allocated"),
              mv(10, "item:lamp", "in:made", "held:free lot=-"), mv(10, "unpriced:lamp", "in:made", "held:free lot=-")], place="aurora", purpose="lamp-shop", lot="job:lamps"),
        shop("tap-35", "water", 1, 4000, 6000, "lantern-works"), shop("tap-45", "ice", 1, 4000, 6000, "lantern-works"), shop("tap-alone", "gas", 1, 4000, 6000, "lantern-works"),
        shop("tap-stranger", "flask", 1, 4000, 6000, "stray"), shop("tap-levels", "plate", 3, 3000, 6000, "lantern-works"),
        shop("stall-dear", "crate", 1, 0, 2000, "vega", 1), shop("stall-cheap", "box", 1, 0, 2000, "vega", 1), shop("lamp-shop", "lamp", 10, 2000, 6000, "vega", 10),
        *[entry(f"rent-{name}", "pay", 4 * DAY, [mv(rent, "cr", purse, "expense:upkeep")], place="aurora", purpose=name) for name, rent in (("stall-dear", 5000), ("stall-cheap", 500))],
        count("count-cash", 7, 134500, "cr", "treasury")]
    names = ("tap-35", "tap-45", "tap-alone", "tap-stranger", "tap-levels", "stall-dear", "stall-cheap", "lamp-shop")
    bid = lambda item, price, depth: quote(item, "aurora", "bid", price, depth, 3)
    rules = policy(7 * DAY, places=PLACES, parties=PARTIES + [{"id": "lantern-works", "kind": "related"}], purposes=[purpose(name, aim="earn") for name in names],
                   quotes=[bid("water", 3500, 10), bid("ice", 4500, 10), bid("flask", 3500, 10), bid("plate", 1500, 1), bid("plate", 1200, 2),
                           quote("crystal", "aurora", "ask", 300, 50, 7), quote("lamp", "aurora", "ask", 900, 50, 7)])
    pays = {"tap-35": (6000 - 4000, 3500 - 4000, "yes", "no", False), "tap-45": (6000 - 4000, 4500 - 4000, "yes", "yes", True), "tap-alone": (6000 - 4000, -4000, "yes", "no", False),
            "tap-stranger": (6000 - 4000, 3500 - 4000, "yes", "no", False), "tap-levels": (6000 - 3000, 1500 + 2 * 1200 - 3000, "yes", "yes", True),
            "stall-dear": (2000 - 5000, None, "no", "no", True), "stall-cheap": (2000 - 500, None, "yes", "no", False), "lamp-shop": (6000 - 2000, 6000 - 2000 - 10 * 300, "yes", "yes", True)}
    expect = {f"verdicts/pays:purpose:{name}/{key}": value for name, row in pays.items() for key, value in zip(("value", "low", "answer", "atLow", "firm"), row)}
    friend = "friends/related|lantern-works|sales|"
    expect.update({
        "position/cash/closing": 100000 + 8 * 6000 - 2 * 4000 - 5000 - 500, "position/stock/closing": 0, "result/net": 4 * 2000 + 3000 - 3000 + 1500 + 4000,
        "result/withoutFriends": 13500 - 3 * 2000 - 3000 - (4000 - 3500), "result/friends/deals": 3 * 2000 + 3000, "result/friends/stays": 4000 - 3500,
        friend + "water/independent": 3500, friend + "water/above": 2500, friend + "water/cost": 4000, friend + "water/stays": 500, friend + "ice/above": 1500, friend + "ice/stays": 0,
        friend + "gas/cost": 4000, friend + "gas/stays": 0, friend + "plate/stays": 0, "friends/unknown|-|sales|flask/stays": 500, "doubts/unknown-party|-|-|-|stray/shifts/without-friends/low": -2000 - 500,
        friend + "gas/priced": 0, friend + "gas/independent": None, friend + "gas/above": 6000, friend + "plate/units": 3, friend + "plate/priced": 3,
        friend + "plate/independent": 3900, friend + "plate/above": 2100, "friends/unknown|-|sales|flask/above": 2500,
        "doubts/unpriced-cost|aurora|lamp|lamp-shop/amount": 10, "doubts/unpriced-cost|aurora|lamp|lamp-shop/worth": 3000, "doubts/unpriced-cost|aurora|lamp|lamp-shop/inputs/0/item": "crystal",
        "doubts/unpriced-cost|aurora|crate|stall-dear/worth": None, "verdicts/pays:purpose:stall-dear/high": -3000, "verdicts/pays:purpose:stall-cheap/high": 1500})
    return [("", books, rules, expect)]


@case
def small_gaps():
    tills = (("treasury", 10000), ("till-2", 5000), ("till-3", 5000))
    books = [
        entry("open", "open", 0, [m for place, amount in tills for m in cash(amount, place)]),
        entry("visit", "serve", DAY, [mv(5000, "cr", "revenue:service", "asset:cash place=treasury")], place="aurora", party="guests"),
        *[entry(f"gone-{place}", "gap", 2 * DAY, [mv(80, "cr", f"asset:cash place={place}", f"equity:unidentified place={place}", "unexplained")]) for place, _ in tills],
        *[count(f"count-{place}", 7, amount - 80 + (5000 if place == "treasury" else 0), "cr", place) for place, amount in tills]]
    places = PLACES + [{"id": place, "parent": None, "kind": "account"} for place, _ in tills[1:]]
    gap = "doubts/unidentified-payment|till-2/"
    one_percent = {"status": "provisional", "reasons/0/count": 3, gap + "amount": 80, gap + "material": True, gap + "why": "sum", gap + "over/0": "kind:unidentified-payment",
                   "verdicts/earned/value": 5000, "verdicts/earned/low": 5000 - 3 * 80, "verdicts/earned/firm": True, "notes/unidentified|out|unidentified|-/amount": 240}
    return [("one-percent", books, policy(7 * DAY, places=places, parties=PARTIES, materiality="200"), one_percent),
            ("at-the-limit", books, policy(7 * DAY, places=places, parties=PARTIES, materiality="240"), {"status": "closed", gap + "material": False, gap + "why": None})]


@case
def turned_round():
    purse = "asset:cash place=treasury"

    def traded(key, day, item, price, cost=None):
        moves = [mv(price, "cr", f"revenue:goods item={item}", purse), mv(cost, "cr", f"asset:stock item={item}", f"expense:goods item={item}", "allocated"), mv(10, f"item:{item}", "held:free", "out:sold")]
        if cost is None:
            moves = [mv(price, "cr", purse, f"asset:stock item={item}"), mv(10, f"item:{item}", "in:bought", "held:free")]
        return entry(key, "buy" if cost is None else "sell", day * DAY, moves, place="aurora", party="vega")

    books = [entry("open", "open", 0, cash(100000) + stock("lamp", 10, 10000, "aurora") + stock("crate", 10, 10000, "aurora")),
             traded("lamps-out", 5, "lamp", 20000, 10000), traded("lamps-back", 8, "lamp", 21000), traded("crates-out", 12, "crate", 20000, 10000), traded("crates-back", 16, "crate", 21000),
             count("count-cash", 14, 119000, "cr", "treasury"), count("count-lamp", 14, 10, "item:lamp", "aurora")]
    rules = policy(14 * DAY, start=7 * DAY, known=17 * DAY, places=PLACES, parties=PARTIES)
    lamps, crates = "doubts/round-trip|aurora|lamp|-|vega/", "doubts/round-trip|aurora|crate|-|vega/"
    before, after = "notes/round-trip|sold-before|stock|vega/", "notes/round-trip|undone-after-the-end|stock|vega/"
    expect = {
        "result/net": 20000 - 10000, "position/stock/closing": 21000, "position/cash/closing": 119000, before + "sold": 20000, before + "cost": 10000, before + "paid": 21000, before + "change": 20000 - 21000,
        after + "sold": 20000, after + "cost": 10000, after + "paid": 21000, after + "change": 10000 - 20000, lamps + "amount": 10, crates + "amount": 10,
        "verdicts/earned/value": 10000, "verdicts/earned/low": 10000 - 1000 - 10000, "verdicts/earned/answer": "yes", "verdicts/earned/atLow": "no", "verdicts/earned/firm": False,
        "verdicts/solvent/value": 140000, "verdicts/solvent/low": 140000 - 21000 - 10000, "verdicts/solvent/firm": True, "things/t1/item": "lamp", "things/t1/amount": 21000}
    return [("", books, rules, expect), *taken_out()]


def taken_out():
    purse, goods = "asset:cash place=treasury", lambda item: f"asset:stock item={item} place=aurora"

    def sold(item, party, at, price, cost):
        return entry("s", "sell", at, [mv(price, "cr", f"revenue:goods item={item}", purse), mv(cost, "cr", goods(item), f"expense:goods item={item}", "allocated"), mv(10, f"item:{item}", "held:free", "out:sold")],
                     place="aurora", party=party)

    def lent(item, party, at, seen, units, price, cost):
        return entry("s/r2", "sell", at, [
            mv(price, "cr", purse, f"revenue:goods item={item}"), mv(cost, "cr", f"expense:goods item={item}", goods(item), "allocated"), mv(units, f"item:{item}", "out:sold", "held:free"),
            mv(price, "cr", "liability:borrowed", purse), mv(cost, "cr", goods(item), f"{goods(item)} lot=s", "allocated"), mv(units, f"item:{item}", "held:free", "held:away lot=s")],
            known=seen, evidence=["b", "proof-b"], corrects="s", revision=2, place="aurora", party=party)

    def back(item, party, at, units, price, cost, more=0):
        return entry("b", "buy", at, [mv(cost, "cr", f"{goods(item)} lot=s", goods(item), "allocated"), mv(units, f"item:{item}", "held:away lot=s", "held:free"), mv(price, "cr", purse, "liability:borrowed"),
                                      *([mv(more, "cr", purse, f"expense:other item={item}")] if more else [])], place="aurora", party=party)

    hour, note, sales, trades, bought = DAY // 24, "notes/round-trip|already-taken-out|stock|", *(f"public/{name}|faction:lantern/" for name in ("exchange_credits_earned", "trades_completed", "posted_purchases"))
    whole = [entry("open", "open", 0, cash(100000) + stock("plate", 10, 8000, "aurora")), sold("plate", "vega", 6 * DAY + hour, 10000, 8000), lent("plate", "vega", 6 * DAY + hour, 7 * DAY + hour, 10, 10000, 8000),
             back("plate", "vega", 7 * DAY + hour, 10, 10000, 8000, 100), count("count-cash", 7, 110000, "cr", "treasury")]
    half = [entry("open", "open", 0, cash(100000) + stock("crate", 10, 8000, "aurora")), sold("crate", "pilot-5", DAY, 8000, 8000), lent("crate", "pilot-5", DAY, 3 * DAY, 5, 4000, 4000),
            back("crate", "pilot-5", 3 * DAY, 5, 4000, 4000), count("count-cash", 7, 104000, "cr", "treasury"), count("count-crate", 7, 5, "item:crate", "aurora")]
    friend = PARTIES + [{"id": "pilot-5", "kind": "related"}]
    return [
        ("next-day", whole, policy(7 * DAY, known=8 * DAY, places=PLACES, parties=PARTIES), {
            "result/net": 0, "position/stock/closing": 8000, "position/borrowings/closing": 10000, "position/cash/closing": 110000, "performance/sales/amount": 0, "doubts/round-trip": None,
            note + "vega/amount": 10, note + "vega/sold": 10000, note + "vega/cost": 8000, note + "vega/paid": 10100, note + "vega/change": 0, note + "vega/entries/0": "s", note + "vega/entries/1": "b",
            sales + "line": 0, sales + "bridge/0/why": "taken-back", sales + "amount": 10000, trades + "line": 0, trades + "amount": 1, bought + "amount": 0}),
        ("half-of-it", half, policy(7 * DAY, places=PLACES, parties=friend, quotes=[quote("crate", "aurora", "bid", 300, 10, 1)]), {
            "result/net": 0, "result/withoutFriends": 5 * 300 - 4000, "position/stock/closing": 4000, "position/borrowings/closing": 0, "performance/sales/amount": 4000,
            note + "pilot-5/amount": 5, note + "pilot-5/sold": 4000, note + "pilot-5/paid": 4000, sales + "line": 4000, sales + "amount": 8000, trades + "line": 1, trades + "amount": 2, bought + "amount": 4000})]


@case
def quiet_and_unsaid():
    open_word = lambda word: mv(1, "count", "memo:contra", f"memo:open:{word}", "agreed")
    books = [
        entry("open", "open", 0, cash(10000) + stock("crate", 2, 1000, "aurora")),
        entry("pack", "begin", DAY, [mv(1000, "cr", "asset:stock item=crate lot=-", "asset:stock item=crate", "allocated"), mv(2, "item:crate", "held:free lot=-", "held:reserved")],
              place="aurora", lot="run-7", purpose="crate-order"),
        entry("guard", "log", 2 * DAY, [mv(3 * 3600000, "ms", "time:available", "time:work")], purpose="watch", actor="pilot-1"),
        entry("told", "agree", 3 * DAY, [open_word("contract"), mv(700, "cr", "memo:contra", "memo:exposed", "agreed")], lot="deal-1", party="vega"),
        entry("not-told", "agree", 3 * DAY, [open_word("contract")], lot="deal-2", party="vega"),
        entry("keep", "take", 4 * DAY, [mv(5, "item:plate", "custody:owner", "held:custody")], place="aurora", lot="parcel-2", party="kestrel"),
        entry("maybe", "act", 5 * DAY, [open_word("uncertain")], place="aurora", lot="try-4"),
        count("count-cash", 7, 10000, "cr", "treasury")]
    aims = (("still", "standing"), ("watch", "standing"), ("crate-order", "order"), ("later-order", "order"))
    rules = policy(7 * DAY, places=PLACES, parties=PARTIES + [{"id": "pilot-1", "kind": "member"}], purposes=[purpose(name, aim="earn", level=level) for name, level in aims])
    expect = {f"verdicts/pays:purpose:{name}/answer": word for name, word in (("still", "quiet"), ("watch", "no"), ("crate-order", "unfinished"), ("later-order", "quiet"))}
    unsaid = "notes/exposure|not-stated|-|-/"
    expect.update({
        "purposes/still/active": False, "purposes/watch/active": True, "purposes/crate-order/active": True, "purposes/later-order/active": False, "verdicts/pays:purpose:watch/bar": 0, "purposes/watch/case/worked": True,
        "verdicts/pays:purpose:still/firm": True, "resources/crate|aurora/states/reserved": 2, unsaid + "count": 2, unsaid + "names/0": "deal-2", unsaid + "names/1": "parcel-2", unsaid + "oldestMs": 3 * DAY,
        "notes/exposure|at-most|-|memo:exposed/amount": 700, "notes/uncertain|-|-|-/count": 1, "notes/uncertain|-|-|-/oldestMs": 5 * DAY, "result/net": 0})
    return [("", books, rules, expect)]


@case
def stock_for_use():
    def used(key, day, item, units, price, place="aurora", line="expense:supplies"):
        return entry(key, "use", day * DAY, [mv(units * price, "cr", f"asset:stock item={item}", line, "allocated"), mv(units, f"item:{item}", "held:free", "out:used")], place=place)

    def sent(key, day, units, source, target):
        return entry(key, "move", day * DAY, [mv(100 * units, "cr", f"asset:stock item=fuel place={source}", f"asset:stock item=fuel place={target}", "allocated"),
                                              mv(units, "item:fuel", f"held:free place={source}", f"held:free place={target}")])

    books = [entry("open", "open", 0, cash(10000) + stock("plate", 1160, 348000, "aurora") + stock("fuel", 100, 10000, "aurora") + stock("lamp", 4, 4000, "aurora"))]
    books += [used(f"plates-{day}", day, "plate", units, 300) for day, units in ((3, 100), (8, 20), (15, 30), (22, 10))]
    books += [
        sent("load-9", 9, 20, "aurora", "hold:lamp"), used("burn-10", 10, "fuel", 20, 100, "hold:lamp", "expense:fuel"), sent("load-22", 22, 30, "aurora", "hold:lamp"),
        sent("back-23", 23, 5, "hold:lamp", "aurora"), used("burn-24", 24, "fuel", 25, 100, "hold:lamp", "expense:fuel"),
        entry("mast", "build", 23 * DAY, [mv(1000, "cr", "asset:stock item=lamp", "asset:plant lot=mast-1", "allocated"), mv(1, "item:lamp", "held:free", "held:service lot=mast-1")], place="aurora"),
        entry("sold", "sell", 24 * DAY, [mv(1500, "cr", "revenue:goods item=lamp", "asset:cash place=treasury"), mv(1000, "cr", "asset:stock item=lamp", "expense:goods item=lamp", "allocated"),
              mv(1, "item:lamp", "held:free", "out:sold")], place="aurora", party="vega")]
    rules = policy(28 * DAY, start=21 * DAY, places=PLACES, parties=PARTIES, quotes=[quote("plate", "aurora", "bid", 100, 50, 28)],
                   uses=[{"item": item, "place": place, "designation": "supply"} for item, place in (("plate", "aurora"), ("fuel", "aurora"), ("lamp", None))])
    expect = {"position/stock/closing": 307500, "notes/policy-gap|price-not-tested/amount": 284000, "notes/policy-gap|price-not-tested/count": 3,
              "values/plate/reachable": 50, "values/plate/covered": 0, "values/plate/impairment": None}
    for item, (place, units, cost, spent, rest, blind) in {"plate": ("aurora", 1000, 300000, 60, 940, 282000), "fuel": ("aurora", 55, 5500, 45, 10, 1000), "lamp": (None, 2, 2000, 1, 1, 1000)}.items():
        expect.update({f"values/{item}/forUse": units, f"values/{item}/forUseCost": cost, f"values/{item}/untested": rest, f"values/{item}/untestedCost": blind})
        expect.update({f"values/{item}/supply/0/place": place, f"values/{item}/supply/0/used": spent, f"values/{item}/supply/0/untested": rest})
    return [("", books, rules, expect)]


@case
def habits():
    purse, lost, paid, support, grant = "asset:cash place=treasury", "expense:loss", "revenue:recovery", "revenue:support", "revenue:grant"
    told = [(3, 4000, purse, lost), (4, 1, support, purse), (5, 1000, grant, purse), (11, 1, support, purse), (12, 1000, grant, purse), (17, 3500, purse, lost),
            (18, 3000, paid, purse), (24, 5500, purse, lost), (25, 2500, paid, purse), (26, 10000, support, purse), (27, 10000, grant, purse)]
    books = [entry("open", "open", 0, cash(50000)), *(entry(f"day-{day}", "post", day * DAY, [mv(amount, "cr", a, b)], party="vega") for day, amount, a, b in told),
             count("count-cash", 28, 64502, "cr", "treasury")]
    rules = policy(28 * DAY, start=21 * DAY, places=PLACES, parties=PARTIES)
    expect = {"status": "closed", "result/net": 17000, "result/repeatable": 4500, "result/once": 12500, "verdicts/repeats/value": 4500}
    before = {"casualties": (4000, 0, 3500, 5500, True), "recoveries": (0, 0, 3000, 2500, False), "support": (1, 1, 0, 10000, False), "grants": (1000, 1000, 0, 10000, True)}
    for line, (*past, amount, repeats) in before.items():
        expect.update({f"performance/{line}/before/{i}": sum for i, sum in enumerate(past)})
        expect.update({f"performance/{line}/amount": amount, f"performance/{line}/repeats": repeats, f"performance/{line}/repeatsBy": "history"})
    return [("", books, rules, expect)]


@case
def long_loans():
    purse, loan, fall = "asset:cash place=treasury", "asset:lent", lambda day: mv(day * DAY, "clock", "memo:contra", "memo:due", "agreed")
    lend = lambda key, day, amount, party, *more: entry(f"{key}-lent", "lend", day * DAY, [mv(amount, "cr", purse, loan), *more], lot=key, party=party)
    books = [entry("open", "open", 0, cash(100000)), lend("open-end", 1, 10000, "vega"), lend("far-date", 1, 10000, "vega", fall(300)), lend("cent-a-week", 1, 10000, "kestrel")]
    books += [entry(f"cent-{week}", "receive", (1 + 7 * week) * DAY, [mv(1, "cr", loan, purse)], lot="cent-a-week", party="kestrel") for week in range(1, 9)]
    books += [
        lend("old-name", 2, 5000, "vega"), lend("twice", 3, 4000, "vega"), lend("pays-interest", 10, 20000, "kestrel", fall(62)),
        entry("interest", "charge", 45 * DAY, [mv(300, "cr", "revenue:interest", "asset:receivable", "agreed")], lot="pays-interest", party="kestrel"),
        entry("renamed", "agree", 50 * DAY, [mv(5000, "cr", f"{loan} lot=old-name", f"{loan} lot=new-name", "agreed"),
              mv(90 * DAY, "clock", "memo:contra lot=new-name", "memo:due lot=new-name", "agreed")], party="vega"),
        entry("twice-more", "lend", 55 * DAY, [mv(4000, "cr", purse, loan)], lot="twice", party="vega"),
        entry("interest-paid", "receive", 56 * DAY, [mv(300, "cr", "asset:receivable", purse)], lot="pays-interest", party="kestrel"),
        entry("twice-paid", "receive", 57 * DAY, [mv(1000, "cr", loan, purse)], lot="twice", party="vega"),
        count("count-cash", 60, 38308, "cr", "treasury")]
    rules = policy(60 * DAY, start=40 * DAY, places=PLACES, parties=PARTIES)
    ours, still = "open/owed-to-us|loans|", "doubts/sits-still|-|-|-|"
    expect = {"status": "provisional", "result/net": 300, "ageing/owed-to-us|loans|cr/amount": 61992, "ageing/owed-to-us|loans|cr/past": 38992, "ageing/owed-to-us|loans|cr/contracts": 6,
              "ageing/owed-to-us|loans|cr/ages/week": 3000, "ageing/owed-to-us|loans|cr/ages/older": 58992, "notes/sits-still|owed-to-us|loans/amount": 38992,
              ours + "twice|vega/renewed": 1000, ours + "pays-interest|kestrel/renewed": 2, ours + "open-end|vega/renewed": 0,
              "notes/sits-still|owed-to-us|loans/count": 5, "notes/sits-still|owed-to-us|loans/oldestMs": DAY, "notes/sits-still|owed-to-us|receivables/amount": None,
              still + "vega/amount": 29000, still + "kestrel/amount": 9992, "verdicts/earned/value": 300, "verdicts/earned/low": -38692, "verdicts/earned/atLow": "no"}
    told = {"open-end|vega": (10000, 1, None, 1, 1, 59, 10000), "far-date|vega": (10000, 1, 300, 1, 31, 29, 10000), "cent-a-week|kestrel": (9992, 1, None, 1, 1, 59, 9992),
            "pays-interest|kestrel": (20000, 10, 62, 56, 62, 0, 0), "new-name|vega": (5000, 2, 90, 2, 32, 28, 5000), "twice|vega": (7000, 3, None, 3, 3, 57, 4000)}
    for name, (amount, since, due, seen, runs, idle, late) in told.items():
        expect.update({f"{ours}{name}/amount": amount, f"{ours}{name}/sinceMs": since * DAY, f"{ours}{name}/dueMs": None if due is None else due * DAY,
                       f"{ours}{name}/evidenceMs": seen * DAY, f"{ours}{name}/runsFromMs": runs * DAY, f"{ours}{name}/idleMs": idle * DAY,
                       f"{ours}{name}/past": late > 0, f"{ours}{name}/pastAmount": late})
    return [("", books, rules, expect)]


@case
def bid_less_fee():
    sale = [{"item": "plate", "place": None, "designation": "sale"}]
    sell = lambda key, day, units, price, fee, cost, place: entry(key, "sell", day * DAY, [
        mv(price, "cr", "revenue:goods item=plate", "asset:cash place=treasury"), *([mv(fee, "cr", "asset:cash place=treasury", "expense:fee item=plate")] if fee else []),
        mv(cost, "cr", "asset:stock item=plate", "expense:goods item=plate", "allocated"), mv(units, "item:plate", "held:free", "out:sold")], place=place, party="vega")
    rules = lambda *quotes: policy(7 * DAY, places=PLACES, parties=PARTIES, uses=sale, quotes=list(quotes))
    count_plates = lambda units, place: count("count-plate", 7, units, "item:plate", place)
    same_place = [entry("open", "open", 0, cash(100000) + stock("plate", 11, 8800, "aurora")), sell("sold", 1, 1, 1000, 50, 800, "aurora"),
                  count("count-cash", 7, 100950, "cr", "treasury"), count_plates(10, "aurora")]
    here = {"rates/aurora/sold": 1000, "rates/aurora/fee": 50, "values/plate/bids/0/net": 820 - 41, "values/plate/covered": 10, "values/plate/charges": 410, "values/plate/brings": 8200 - 410,
            "values/plate/travels": 0, "values/plate/atMost": False, "values/plate/impairment": 8000 - 7790, "doubts/impairment-indicated|aurora|plate|-|-|-/amount": 210,
            "verdicts/earned/value": 1000 - 50 - 800, "verdicts/earned/low": 150 - 210, "verdicts/earned/atLow": "no", "performance/impairment/amount": None, "status": "provisional"}
    elsewhere = [entry("open", "open", 0, cash(100000) + stock("plate", 10, 8000, "quarry") + stock("plate", 1, 800, "aurora")), sell("sold", 1, 1, 1000, 50, 800, "aurora"),
                 count("count-cash", 7, 100950, "cr", "treasury"), count_plates(10, "quarry")]
    there = {"values/plate/charges": 450, "values/plate/brings": 9000 - 450, "values/plate/travels": 10, "values/plate/atMost": True, "values/plate/impairment": 0, "notes/policy-gap|bid-at-most/names/0": "plate",
             "doubts/impairment-indicated|quarry|plate|-|-|-/amount": None}
    dear = [entry("open", "open", 0, cash(100000) + stock("plate", 12, 9600, "aurora") + stock("plate", 1, 800, "borealis")), sell("sold-1", 1, 1, 1000, 100, 800, "aurora"),
            sell("sold-2", 2, 1, 1000, 200, 800, "aurora"), sell("sold-3", 2, 1, 900, 0, 800, "borealis"), entry("sold-2-back", "correct", 2 * DAY, [
                mv(1000, "cr", "asset:cash place=treasury", "revenue:goods item=plate"), mv(200, "cr", "expense:fee item=plate", "asset:cash place=treasury"),
                mv(800, "cr", "expense:goods item=plate", "asset:stock item=plate", "allocated"), mv(1, "item:plate", "out:sold", "held:free")], place="aurora", party="vega", known=3 * DAY,
                corrects="sold-2", revision=2), sell("sold-4", 3, 1, 500, 100, 800, "aurora")]
    best = {"rates/aurora/sold": 500, "rates/aurora/fee": 100, "rates/borealis/sold": 900, "rates/borealis/fee": 0, "values/plate/bids/0/place": "borealis", "values/plate/bids/0/net": 900,
            "values/plate/bids/1/place": "aurora", "values/plate/bids/1/net": 1000 - 200, "values/plate/covered": 10, "values/plate/charges": 6 * 200, "values/plate/brings": 4 * 900 + 6 * 800,
            "values/plate/travels": 4, "values/plate/atMost": True, "values/plate/impairment": 0}
    many = [entry("open", "open", 0, cash(100000) + stock("plate", 1000, 700000, "quarry") + stock("gas", 10, 1000, "quarry")), entry("sold", "sell", DAY, [
        mv(10000, "cr", "revenue:goods item=gas", "asset:cash place=treasury"), mv(1000, "cr", "asset:cash place=treasury", "expense:fee item=gas"),
        mv(1000, "cr", "asset:stock item=gas", "expense:goods item=gas", "allocated"), mv(10, "item:gas", "held:free", "out:sold")], place="quarry", party="kestrel")]
    nearly = {"rates/quarry/sold": 10000, "rates/quarry/fee": 1000, "values/plate/bids/0/place": "quarry", "values/plate/bids/0/net": 718 - 72, "values/plate/bids/1/place": "borealis", "values/plate/bids/1/net": 646,
              "values/plate/charges": 71800, "values/plate/brings": 718000 - 71800, "values/plate/impairment": 700000 - 646200}
    return [("", same_place, rules(quote("plate", "aurora", "bid", 820, 10, 6)), here), ("elsewhere", elsewhere, rules(quote("plate", "aurora", "bid", 900, 10, 6)), there),
            ("nearly-as-good", many, rules(quote("plate", "quarry", "bid", 718, 1000, 6), quote("plate", "borealis", "bid", 646, 1000, 6)), nearly),
            ("best-after-fee", dear, rules(quote("plate", "aurora", "bid", 1000, 20, 6), quote("plate", "borealis", "bid", 900, 4, 6)), best)]


@case
def open_work():
    def begin(lot, day, cost, units, makes, owed=0, aside=0, purpose=None):
        said = [mv(owed, "cr", "memo:contra", "memo:committed", "agreed")] if owed else []
        kept = [mv(aside, "cr", "asset:stock item=ore lot=-", "asset:stock item=ore", "allocated"), mv(1, "item:ore", "held:free lot=-", "held:reserved")] if aside else []
        return entry(f"{lot}-begins", "begin", day * DAY, [
            mv(cost, "cr", "asset:stock item=ore lot=-", "asset:wip", "allocated"), mv(units, "item:ore", "held:free lot=-", "held:job"), mv(1, "count", "memo:contra", "memo:open:job", "agreed"),
            *(mv(n, f"item:{name}", "memo:contra", "memo:open:product", "agreed") for name, n in makes), *said, *kept], place="foundry", lot=lot, purpose=purpose)
    ore = lambda units, cost: entry("open", "open", 0, cash(100000) + stock("ore", units, cost, "foundry"))
    counted = lambda day: [count("count-cash", day, 100000, "cr", "treasury")]
    rules = lambda end, *quotes, uses=(): policy(end * DAY, places=PLACES, parties=PARTIES, purposes=[purpose("plates", level="order", aim="earn")], quotes=list(quotes), uses=list(uses))
    row, odd = "jobs/job-1/", "doubts/impairment-indicated|foundry|plate|plates|-|job-1/"
    one = lambda day: [ore(35, 7000), begin("job-1", 1, 7000, 35, [("plate", 10)], owed=500, purpose="plates"), *counted(day)]
    bid = lambda day: quote("plate", "foundry", "bid", 600, 10, day)
    tested = {row + "place": "foundry", row + "purpose": "plates", row + "cost": 7000, row + "aside": 0, row + "toPay": 500, row + "products/plate/covered": 10, row + "products/plate/brings": 6000,
              row + "worth": 6000, row + "impairment": 1500, row + "pastAmount": 0, row + "atMost": True, row + "count": 1, odd + "amount": 1500, odd + "lines/0/line": "work-in-progress",
              "verdicts/earned/value": 0, "verdicts/earned/low": -7000, "verdicts/pays:purpose:plates/low": -7000, "position/work-in-progress/closing": 7000, "performance/impairment/amount": None,
              "open/work|open-work|job-1|-/count": 1, "notes/policy-gap|bid-at-most/names/0": "lot:job-1", "notes/policy-gap|price-not-tested/count": None}
    two = [entry("open", "open", 0, cash(100000) + stock("ore", 19, 10000, "foundry") + stock("scrap", 6, 60, "foundry")),
           entry("sold", "sell", DAY, [mv(100, "cr", "revenue:goods item=scrap", "asset:cash place=treasury"), mv(10, "cr", "asset:cash place=treasury", "expense:tax item=scrap"),
                 mv(10, "cr", "asset:stock item=scrap", "expense:goods item=scrap", "allocated"), mv(1, "item:scrap", "held:free", "out:sold")], place="foundry", party="vega"),
           begin("job-1", 2, 9000, 18, [("lamp", 4), ("scrap", 10)], aside=1000)]
    bids = [quote("lamp", "foundry", "bid", 1500, 2, 6), quote("scrap", "foundry", "bid", 100, 6, 6), quote("scrap", "foundry", "bid", 50, 9, 6)]
    shared = {"values/scrap/forSale": 5, "values/scrap/charges": 50, "values/scrap/brings": 450, row + "cost": 9000, row + "aside": 1000, row + "toPay": 0,
              row + "products/lamp/covered": 2, row + "products/lamp/charges": 300, row + "products/lamp/brings": 2700, row + "products/scrap/covered": 10, row + "products/scrap/charges": 55,
              row + "products/scrap/brings": 495, row + "worth": 2 * 2700 + 495, row + "impairment": 2225, row + "atMost": False,
              "doubts/impairment-indicated|foundry|-|-|-|job-1/amount": 2225}
    blind = [ore(6, 600), *counted(7), begin("job-1", 1, 300, 3, []), begin("job-2", 1, 200, 2, [("relic", 1)]), begin("job-3", 1, 100, 1, [("plate", 4)])]
    untold = {f"jobs/job-{n}/impairment": None for n in (1, 2, 3)} | {f"jobs/job-{n}/worth": None for n in (1, 2, 3)} | {
        "jobs/job-3/products/plate/use": "supply", "jobs/job-3/products/plate/covered": 0, "jobs/job-2/products/relic/covered": 0, "notes/policy-gap|price-not-tested/count": 3,
        "notes/policy-gap|price-not-tested/names/0": "lot:job-1", "notes/policy-gap|price-not-tested/amount": 600, "position/work-in-progress/closing": 600}
    old = {row + "impairment": 0, row + "pastAmount": 7000, "doubts/sits-still|foundry|-|plates|-|job-1/amount": 7000, odd + "amount": None, "verdicts/earned/low": -7000}
    plates = [{"item": "plate", "place": "foundry", "designation": "supply"}]
    return [("", one(7), rules(7, bid(6)), tested), ("two-products", two, rules(7, *bids), shared), ("not-said", blind, rules(7, bid(6), uses=plates), untold), ("waits-too-long", one(12), rules(12, bid(11)), old)]


@case
def loan_again():
    purse, loan = "asset:cash place=treasury", "asset:lent"
    lend = lambda key, day, amount, party: entry(f"{key}-lent", "lend", day * DAY, [mv(amount, "cr", purse, loan)], lot=key, party=party)
    back = lambda key, day, amount, party: entry(f"{key}-paid", "receive", day * DAY, [mv(amount, "cr", loan, purse)], lot=key, party=party)
    books = [
        entry("open", "open", 0, cash(100000)), lend("first", 1, 10000, "vega"), back("first", 6, 10000, "vega"), lend("second", 7, 15000, "vega"),
        lend("old", 2, 4000, "kestrel"), lend("new", 8, 3000, "kestrel"), back("old", 10, 4000, "kestrel"),
        lend("one", 1, 2000, "pilot-1"), back("one", 3, 2000, "pilot-1"), lend("two", 4, 2000, "pilot-1"), back("two", 5, 2000, "pilot-1"), lend("three", 6, 2000, "pilot-1"),
        lend("early", 1, 500, "yard"), back("early", 2, 500, "yard"), lend("late", 10, 500, "yard"), count("count-cash", 12, 100000 - 15000 - 3000 - 2000 - 500, "cr", "treasury")]
    rules = policy(12 * DAY, places=PLACES, parties=[*PARTIES, {"id": "yard", "kind": "independent"}])
    expect = {"ageing/owed-to-us|loans|cr/amount": 20500, "ageing/owed-to-us|loans|cr/past": 10000 + 3000 + 2000, "ageing/owed-to-us|loans|cr/ages/older": 0,
              "ageing/owed-to-us|loans|cr/ages/month": 10000 + 3000 + 2000, "ageing/owed-to-us|loans|cr/ages/week": 5000, "ageing/owed-to-us|loans|cr/ages/three-days": 500}
    told = {"second|vega": (15000, 7, 1, 11, 10000, 10000), "new|kestrel": (3000, 8, 2, 10, 3000, 3000), "three|pilot-1": (2000, 6, 1, 11, 2000, 2000), "late|yard": (500, 10, 10, 2, 0, 0)}
    for name, (amount, since, runs, idle, late, renewed) in told.items():
        row = f"open/owed-to-us|loans|{name}/"
        expect.update({row + "amount": amount, row + "sinceMs": since * DAY, row + "runsFromMs": runs * DAY, row + "idleMs": idle * DAY, row + "past": late > 0, row + "pastAmount": late,
                       row + "renewed": renewed, row + "count": 1})
    return [("", books, rules, expect)]


@case
def strangers():
    late = [{"revision": 1, "effectiveMs": str(2 * DAY), "admittedMs": str(2 * DAY), "status": "active", "officer": "steward", "authority": "vote-3", "ceiling": None}]
    books = [
        entry("open", "open", 0, cash(10000) + stock("relic", 5, 500, "aurora")),
        entry("sold", "sell", DAY, [
            mv(2000, "cr", "revenue:goods item=relic", "asset:cash place=treasury"), mv(500, "cr", "asset:stock item=relic", "expense:goods item=relic", "allocated"),
            mv(5, "item:relic", "held:free", "out:sold"), mv(5, "metric:relics-sold", "outcome:measured", "outcome:achieved")],
            place="aurora", party="vega", purpose="relic-run", actor="pilot-1"),
        entry("back", "buy", 3 * DAY, [mv(900, "cr", "asset:cash place=treasury", "asset:stock item=relic"), mv(2, "item:relic", "in:bought", "held:free")],
              place="aurora", party="vega"),
        entry("walk-in", "serve", 4 * DAY, [mv(300, "cr", "revenue:service", "asset:cash place=treasury")], place="aurora"),
        count("count-cash", 7, 11400, "cr", "treasury"), count("count-relic", 7, 2, "item:relic", "aurora")]
    rules = policy(7 * DAY, places=PLACES, parties=PARTIES[:1], purposes=[purpose("relic-run", level="order", aim="move", goals=[("relics-sold", 5)], revisions=late)])
    odd, trip = "doubts/unknown-party|-|-|-|", "doubts/round-trip|aurora|relic|relic-run|vega/"
    expect = {
        "status": "provisional", "result/net": 1800, "performance/sales/unknown": 2000, "performance/services/unknown": 300,
        odd + "vega/amount": 2000, odd + "vega/worth": 2000, odd + "vega/why": "turns", odd + "vega/turns/0": "pays:place:aurora", odd + "-/amount": 300, odd + "-/why": None,
        trip + "amount": 2, trip + "worth": 700, trip + "why": "jointly", trip + "owner": "steward",
        "verdicts/earned/value": 1800, "verdicts/earned/low": 1800 - 700, "verdicts/earned/firm": True, "verdicts/without-friends/low": 1800 - (2000 - 500) - 300 - 700,
        "verdicts/pays:place:aurora/low": 1800 - 2000 - 300 - 700, "verdicts/pays:place:aurora/firm": False, "verdicts/solvent/low": 11400 + 900 - 900 - 2000 - 300, "doubts/price-not-tested|aurora|relic/amount": 900, "things/t1/line": "stock", "things/t1/item": "relic", "things/t1/amount": 900, "verdicts/pays-debts/low": 11400 - 2000 - 300, "trust/vega/paidAbove": 2000, "trust/-/paidAbove": 300,
        "notes/round-trip|sold-and-bought-back|stock|vega/sold": 2 * 400, "notes/round-trip|sold-and-bought-back|stock|vega/cost": 2 * 100,
        "notes/round-trip|sold-and-bought-back|stock|vega/paid": 900, "notes/round-trip|sold-and-bought-back|stock|vega/change": 2 * 100 - 900,
        "notes/round-trip|sold-and-bought-back|stock|vega/amount": 2, "notes/round-trip|sold-and-bought-back|stock|vega/unit": "item:relic",
        "notes/round-trip|sold-and-bought-back|stock|vega/count": 2, "notes/round-trip|sold-and-bought-back|stock|vega/oldestMs": DAY,
        "notes/related-party|unknown/revenue": 2300, "notes/related-party|unknown/cost": 500, "notes/related-party|unknown/parties": 1,
        "notes/related-party|unknown/goods/0/sold": 5, "notes/related-party|unknown/goods/0/bought": 2,
        "notes/attribution|revenue-with-a-known-party/amount": 0, "notes/attribution|revenue-with-a-known-party/of": 2300,
        "outcomes/relic-run|relics-sold/achieved": 5, "outcomes/relic-run|relics-sold/state": "set-late", "outcomes/relic-run|relics-sold/setMs": 2 * DAY,
        "outcomes/relic-run|relics-sold/begunMs": DAY, "verdicts/reached:relic-run:relics-sold/answer": "unknown", "verdicts/reached:relic-run:relics-sold/firm": False,
        "notes/policy-gap|goal-set-late/names/0": "relic-run:relics-sold", "resources/relic|aurora/cost": 900, "resources/relic|aurora/closing": 2}
    return [("", books, rules, expect)]


@case
def stocktake():
    books = [
        entry("open", "open", 0, cash(5000) + stock("water", 10, 1000, "aurora") + stock("water", 4, 800, "borealis") + stock("ice", 6, 600, "aurora")
              + stock("plate", 2, 100, "quarry") + stock("relic", 2, 50, "borealis")),
        count("count-water-a", 2, 10, "item:water", "aurora"),
        entry("use", "serve", 4 * DAY, [mv(300, "cr", "asset:stock item=water", "expense:supplies item=water", "allocated"), mv(3, "item:water", "held:free", "out:used")],
              place="aurora"),
        count("count-water-b", 7, 3, "item:water", "borealis"),
        entry("count-ice", "count", 7 * DAY, [
            mv(1, "count", "memo:contra", "memo:counted"), mv(5, "item:ice", "memo:contra", "memo:counted"), mv(1, "item:ice", "held:free", "out:missing", "unexplained"),
            mv(100, "cr", "asset:stock", "equity:unidentified", "unexplained")], place="aurora", item="ice"),
        count("count-plate", 6, 2, "item:plate", "quarry", known=8 * DAY),
        entry("count-relic", "count", 7 * DAY, [mv(1, "count", "memo:contra", "memo:unknown")], place="borealis", item="relic"),
        count("count-cash", 7, 5000, "cr", "treasury")]
    rules = policy(7 * DAY, places=PLACES, uses=[{"item": "water", "place": None, "designation": "supply"}])
    seen, left = "counts/item:", "doubts/"
    expect = {
        "status": "provisional", "result/net": -300,
        seen + "water|aurora/books": 7, seen + "water|aurora/counted": 10, seen + "water|aurora/ageMs": 5 * DAY, seen + "water|aurora/difference": 0,
        seen + "water|aurora/unbooked": 0, seen + "water|aurora/since": -3, seen + "water|aurora/state": "stale",
        seen + "water|borealis/books": 4, seen + "water|borealis/counted": 3, seen + "water|borealis/difference": -1, seen + "water|borealis/unbooked": -1,
        seen + "water|borealis/state": "open", seen + "ice|aurora/books": 5, seen + "ice|aurora/counted": 5, seen + "ice|aurora/difference": -1,
        seen + "ice|aurora/unbooked": 0, seen + "ice|aurora/state": "differs", seen + "plate|quarry/state": "late", seen + "plate|quarry/counted": None,
        seen + "plate|quarry/entries/0": "count-plate", seen + "relic|borealis/state": "missing", seen + "relic|borealis/entries/0": "count-relic",
        left + "stale-count|aurora|water/amount": 7, left + "stale-count|aurora|water/worth": 700, left + "count-not-booked|borealis|water/amount": 1,
        left + "count-not-booked|borealis|water/worth": 200, left + "missing-goods|aurora|ice/amount": 100, left + "uncounted|quarry|plate/worth": 100,
        left + "uncounted|borealis|relic/worth": 50, "verdicts/earned/low": -1450, "verdicts/earned/high": -300, "verdicts/in-stock:water:aurora/low": 0,
        "verdicts/in-stock:water:aurora/high": 10, "verdicts/in-stock:water:borealis/low": 3, "verdicts/in-stock:water:borealis/firm": True,
        "notes/count|stale/amount": 700, "notes/count|open/amount": 800, "notes/count|differs/amount": 500, "notes/count|late/amount": 100, "notes/count|missing/amount": 50,
        "notes/unexplained-goods|out|-|ice/amount": 1, "open/missing|unidentified|-|-/amount": 100, "open/missing|unexplained-loss|-|-/amount": 1}
    return [("", books, rules, expect)]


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
        "status": "provisional", "trust/pilot-1/paidIn": 30000, "trust/pilot-2/paidIn": 20000 - 2500, "verdicts/solvent/value": 44000, "verdicts/solvent/low": 44000 - 47500,
        "verdicts/pays-debts/low": 44000 - 47500, "doubts/paid-in-lately|-|-|-|pilot-1/why": "jointly", "doubts/paid-in-lately|-|-|-|pilot-2/amount": 17500,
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
                   uses=[{"item": "relic", "place": None, "designation": "sale"}],
                   quotes=[quote("relic", "aurora", "bid", 200, 5, 7), quote("relic", "borealis", "bid", 320, 5, 5)])
    expect = {
        "status": "closed",
        "values/relic/bids/0/place": "borealis", "values/relic/bids/0/stale": True, "values/relic/bids/0/used": 0, "values/relic/bids/1/used": 3,
        "values/relic/proceeds": 600, "values/relic/forSaleCost": 600, "values/relic/covered": 3, "values/relic/untested": 0, "values/relic/impairment": 0,
        "notes/stale-price|bid/count": 1,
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
        "status": None, "reasons/0/reason": "a-check-fails", "reasons/0/names/0": "own-dealings-eliminated", "reasons/1/reason": "an-open-item-could-change-a-decision",
        "result/net": 4050, "position/cash/closing": 13900, "checks/own-dealings-eliminated/holds": False, "checks/assets-equal-claims/holds": True,
        "notes/clock-missing|effective|-|-/count": 2, "notes/clock-missing|effective|-|-/amount": 550, "notes/clock-missing|admitted|-|-/count": 1,
        "notes/clock-missing|observed|-|-/count": 1, "notes/after-the-period|other|-|-/count": 1,
        "notes/suspected-repeat|-|-|-/count": 1, "notes/asserted|revenue|services|-/amount": 900, "notes/no-evidence|revenue|services|-/amount": 400,
        "notes/policy-gap|place-not-listed|-|-/names/0": "quarry",
        "doubts/no-clock|-|-|-/amount": 300 + 250, "doubts/asserted|-|-|-/amount": 900,
        "doubts/no-evidence|-|-|-/amount": 400, "doubts/suspected-repeat|-|-|-/amount": 700, "doubts/unpriced-cost|quarry|ore|-/amount": 4,
        "doubts/uncounted|treasury|-|-/amount": 13900, "resources/ore|quarry/unpriced": 2, "resources/ore|quarry/unpricedOut": 4,
        "notes/unpriced|held|-|ore/amount": 2, "notes/unpriced|used|-|ore/amount": 4,
        "verdicts/earned/value": 4050, "verdicts/earned/high": 4350, "verdicts/earned/low": 4050 - 2000 - 13900 - 2 * 500}
    return [("", books, rules, expect)]


HOUR = DAY // 24


@case
def one_pilot():
    fuel, ore = "asset:stock item=fuel place=hold:lamp", "asset:stock item=ore place=hold:lamp"
    purse, trip = "asset:cash place=wallet", "asset:wip lot=trip-1"
    step = lambda key, kind, hour, moves, **at: entry(key, kind, hour * HOUR, moves, entity="pilot-1", **at)
    books = [
        step("open", "open", 0, [mv(15000, "cr", "equity:opening", purse), mv(8000, "cr", "equity:opening", fuel), mv(40, "item:fuel", "in:opening", "held:free")], place="hold:lamp"),
        step("insure", "pay", 1, [mv(700, "cr", purse, "asset:advance lot=policy-1 party=insurer")]),
        step("burn", "burn", 2, [mv(2000, "cr", fuel, trip, "allocated"), mv(10, "item:fuel", "held:free", "out:spent")], place="hold:lamp"),
        step("land", "mine", 4, [mv(2000, "cr", trip, ore, "allocated"), mv(20, "item:ore", "in:mined", "held:free")], place="hold:lamp"),
        step("sell", "sell", 5, [mv(7500, "cr", "revenue:goods item=ore", purse), mv(1500, "cr", ore, "expense:goods item=ore", "allocated"),
                                 mv(15, "item:ore", "held:free", "out:sold")], place="hold:lamp", party="aurora-market"),
        step("mission", "serve", 6, [mv(3000, "cr", "revenue:service", purse), mv(500, "cr", ore, "expense:supplies item=ore", "allocated"),
                                     mv(5, "item:ore", "held:free", "out:used")], place="hold:lamp", party="aurora-market"),
        step("refuel", "buy", 7, [mv(2500, "cr", purse, fuel), mv(10, "item:fuel", "in:bought", "held:free")], place="hold:lamp", party="aurora-market"),
        step("cover", "use", 24, [mv(100, "cr", "asset:advance lot=policy-1 party=insurer", "expense:premium", "allocated")]),
        step("count-cash", "count", 24, [mv(1, "count", "memo:contra", "memo:counted"), mv(22100, "cr", "memo:contra", "memo:counted"),
                                         mv(200, "cr", "asset:cash", "equity:unidentified", "unexplained")], place="wallet"),
        step("count-fuel", "count", 24, [mv(1, "count", "memo:contra", "memo:counted"), mv(40, "item:fuel", "memo:contra", "memo:counted")], place="hold:lamp", item="fuel")]
    rules = policy(DAY, entity="pilot-1", materiality="230", parties=[{"id": "aurora-market", "kind": "autonomous"}, {"id": "insurer", "kind": "autonomous"}],
                   uses=[{"item": "fuel", "place": "hold:lamp", "designation": "supply"}])
    expect = {
        "status": "closed", "equity/opening/amount": 23000, "equity/result/amount": 7500 + 3000 - 2000 - 100, "equity/unidentified/amount": -200, "equity/closing/amount": 31200,
        "position/cash/opening": 15000, "position/cash/closing": 22100, "position/stock/closing": 6000 + 2500, "position/advances/closing": 600,
        "performance/sales/amount": 7500, "performance/services/amount": 3000, "performance/cost-of-sales/amount": 1500, "performance/supplies/amount": 500,
        "performance/insurance/amount": 100, "result/net": 8400, "result/paidBy/autonomous": 10500, "result/withoutFriends": 8400,
        "liquidity/opening": 15000, "liquidity/operating": 7500 + 3000 - 2500 - 700, "liquidity/unidentified": -200, "liquidity/closing": 22100,
        "liquidity/lowest/amount": 15000 - 700, "liquidity/lowest/atMs": HOUR, "cash/unidentified|unidentified/out": 200,
        "resources/fuel|hold:lamp/closing": 40, "resources/fuel|hold:lamp/out/spent": 10, "resources/fuel|hold:lamp/in/bought": 10, "resources/fuel|hold:lamp/counted": 40,
        "resources/fuel|hold:lamp/cost": 8500, "resources/ore|hold:lamp/in/mined": 20, "resources/ore|hold:lamp/out/sold": 15, "resources/ore|hold:lamp/out/used": 5,
        "resources/ore|hold:lamp/closing": 0, "doubts/unidentified-payment|wallet|-|-|-/amount": 200, "doubts/unidentified-payment|wallet|-|-|-/material": False,
        "verdicts/earned/low": 8200, "verdicts/earned/high": 8400, "verdicts/earned/firm": True, "lists/open-items/says": "listed", "lists/friends/says": "listed",
        "lists/free-help/says": "none", "lists/capital/says": "none", "notes/unidentified|out|unidentified|-/oldestMs": DAY}
    return [("", books, rules, expect)]


@case
def barter():
    water, plate = "asset:stock item=water place=aurora", "asset:stock item=plate place=aurora"
    books = [entry("open", "open", 0, cash(1000) + stock("water", 10, 5000, "aurora")),
             entry("swap", "trade", DAY, [mv(4000, "cr", water, plate, "allocated"), mv(8, "item:water", "held:free", "out:sold"), mv(4, "item:plate", "in:bought", "held:free")],
                   place="aurora", party="vega"),
             count("count-cash", 2, 1000, "cr", "treasury"), count("count-water", 2, 2, "item:water", "aurora"), count("count-plate", 2, 4, "item:plate", "aurora")]
    rules = policy(2 * DAY, materiality="60", places=PLACES, parties=PARTIES, uses=[{"item": "plate", "place": "aurora", "designation": "supply"}])
    expect = {
        "status": "closed", "result/net": 0, "verdicts/earned/answer": "even", "resources/water|aurora/value/released": 4000, "resources/water|aurora/value/moved": 0,
        "resources/water|aurora/cost": 1000, "resources/plate|aurora/value/added": 4000, "resources/plate|aurora/value/moved": 0, "resources/plate|aurora/cost": 4000,
        "position/stock/closing": 5000, "position/stock/within/supply/amount": 4000, "position/stock/within/undesignated/amount": 1000,
        "position/stock/within/sale/amount": 0, "resources/water|aurora/out/sold": 8, "resources/plate|aurora/in/bought": 4, "public/trades_completed|faction:lantern/amount": 1}
    return [("", books, rules, expect)]


@case
def friends():
    books = [entry("open", "open", 0, cash(10000) + stock("water", 10, 2000, "aurora")),
             entry("favour", "sell", DAY, [mv(2000, "cr", "revenue:goods item=water", "asset:cash place=treasury"),
                                           mv(600, "cr", "asset:stock item=water", "expense:goods item=water", "allocated"), mv(3, "item:water", "held:free", "out:sold")],
                   place="aurora", party="vega"),
             entry("favour/r2", "sell", DAY, [
                 mv(2000, "cr", "revenue:goods item=water party=lantern-works", "revenue:goods item=water party=vega"),
                 mv(600, "cr", "expense:goods item=water party=vega", "expense:goods item=water party=lantern-works", "allocated"),
                 mv(3, "item:water", "out:sold party=vega", "out:sold party=lantern-works")], known=2 * DAY, corrects="favour", revision=2, place="aurora"),
             entry("grant", "grant", 2 * DAY, [mv(500, "cr", "revenue:grant party=reserve", "asset:cash place=treasury")]),
             entry("burn", "burn", 3 * DAY, [mv(700, "cr", "asset:cash place=treasury", "expense:fuel")]),
             count("count-cash", 4, 11800, "cr", "treasury"), count("count-water", 4, 7, "item:water", "aurora")]
    rules = policy(4 * DAY, materiality="100", places=PLACES, parties=[*PARTIES, {"id": "lantern-works", "kind": "related"}, {"id": "reserve", "kind": "authority"}],
                   uses=[{"item": "water", "place": "aurora", "designation": "supply"}])
    expect = {
        "status": "provisional", "trust/lantern-works/paidAbove": 2000, "trust/lantern-works/rest": 0, "doubts/friend-paid|-|-|-|lantern-works/amount": 2000,
        "doubts/friend-paid|-|-|-|lantern-works/why": "amount", "verdicts/solvent/value": 11800 + 1400, "verdicts/solvent/low": 11800 + 1400 - 2000 - 1400, "verdicts/pays-debts/low": 11800 - 2000,
        "doubts/price-not-tested|aurora|water/amount": 1400, "doubts/price-not-tested|aurora|water/why": None,
        "verdicts/earned/low": 2000 - 600 + 500 - 700, "result/net": 2000 - 600 + 500 - 700, "result/repeatable": 1200 - 500, "result/once": 500, "result/withoutFriends": 1200 - 2000 + 600,
        "result/paidBy/related": 2000, "result/paidBy/authority": 500, "result/paidBy/independent": 0, "performance/sales/related": 2000,
        "verdicts/earned/answer": "yes", "verdicts/repeats/answer": "yes", "verdicts/without-friends/value": -200, "verdicts/without-friends/answer": "no",
        "notes/related-party|related|-|lantern-works/revenue": 2000, "parties/lantern-works/revenue": 2000, "parties/lantern-works/net": 2000 - 600, "parties/lantern-works/kind": "related",
        "parties/vega/revenue": 0, "parties/vega/net": 0, "resources/water|aurora/out/sold": 3, "public/credits_earned|faction:lantern/amount": 2000,
        "public/exchange_credits_earned|faction:lantern/amount": 2000, "public/trades_completed|faction:lantern/amount": 1}
    return [("", books, rules, expect)]


@case
def favors():
    purse = "asset:cash place=treasury"
    ship = "lot=ship:hauler-1"

    def buy(item, units, price, party):
        return entry(f"buy-{item}", "buy", DAY, [mv(price, "cr", purse, f"asset:stock item={item}"), mv(units, f"item:{item}", "in:bought", "held:free")], place="aurora", party=party)

    def sell(item, units, price, cost, party, purpose, key="sell"):
        return entry(f"{key}-{item}", "sell", 3 * DAY, [mv(price, "cr", f"revenue:goods item={item}", purse), mv(cost, "cr", f"asset:stock item={item}", f"expense:goods item={item}", "allocated"),
                                                        mv(units, f"item:{item}", "held:free", "out:sold")], place="aurora", party=party, purpose=purpose)

    ask = lambda item, price, depth=10: quote(item, "borealis", "ask", price, depth, 1)
    parties = PARTIES + [{"id": "pilot-5", "kind": "related"}, {"id": "lantern-works", "kind": "related"}, {"id": "pilot-2", "kind": "member"}]
    names = ("tap-6", "tap-4", "tap-stranger", "lamp-bench")
    books = [
        entry("open", "open", 0, cash(100000) + [mv(8000, "cr", "equity:opening", f"asset:plant item=hauler {ship} place=aurora"),
                                                 mv(1, "item:hauler", "in:opening place=aurora", f"held:service {ship} place=aurora")]),
        buy("water", 10, 1000, "pilot-5"), buy("ice", 10, 1000, "pilot-5"), buy("flask", 10, 1000, "stray"), buy("wire", 10, 1000, "pilot-5"),
        buy("ore", 10, 3000, "pilot-2"), buy("fuel", 1, 300, "pilot-5"),
        entry("lamps", "make", 2 * DAY, [mv(1000, "cr", "asset:stock item=wire lot=-", "asset:wip", "allocated"), mv(10, "item:wire", "held:free lot=-", "out:spent"),
                                         mv(1000, "cr", "asset:wip", "asset:stock item=lamp lot=-", "allocated"), mv(10, "item:lamp", "in:made", "held:free lot=-")],
              place="aurora", purpose="lamp-bench", lot="job:lamps"),
        sell("water", 10, 5000, 1000, "guests", "tap-6"), sell("ice", 10, 5000, 1000, "guests", "tap-4"), sell("flask", 10, 5000, 1000, "guests", "tap-stranger"),
        sell("lamp", 6, 3000, 600, "guests", "lamp-bench"), sell("lamp", 2, 800, 200, "lantern-works", "lamp-bench", "favor"),
        entry("burn", "burn", 4 * DAY, [mv(300, "cr", "asset:stock item=fuel", "expense:fuel", "allocated"), mv(1, "item:fuel", "held:free", "out:used")], place="aurora"),
        entry("fire", "lose", 4 * DAY, [mv(100, "cr", "asset:stock item=lamp", "expense:loss:fire item=lamp", "allocated"), mv(1, "item:lamp", "held:free", "out:lost")],
              place="aurora", purpose="lamp-bench"),
        entry("hauler", "sell", 4 * DAY, [mv(100, "cr", f"asset:plant item=hauler {ship}", purse), mv(7900, "cr", f"asset:plant item=hauler {ship}", f"expense:impairment:disposal item=hauler {ship}", "allocated"),
                                          mv(1, "item:hauler", f"held:service {ship}", f"out:sold {ship}")], place="aurora", party="pilot-5"),
        count("count-cash", 7, 111600, "cr", "treasury"), count("count-ore", 7, 10, "item:ore", "aurora"), count("count-lamp", 7, 1, "item:lamp", "aurora")]
    rules = policy(7 * DAY, places=PLACES, parties=parties, purposes=[purpose(name, aim="earn") for name in names],
                   quotes=[ask("water", 600), ask("ice", 400), ask("flask", 600), ask("wire", 300), ask("ore", 100), ask("fuel", 1700), quote("hauler", "aurora", "bid", 9000, 1, 4)])
    pays = {"tap-6": (5000 - 1000, 10 * 600 - 1000, 5000 - 10 * 600, "yes", "no", False), "tap-4": (5000 - 1000, 10 * 400 - 1000, 5000 - 10 * 400, "yes", "yes", True),
            "tap-stranger": (5000 - 1000, 0, 4000, "yes", "yes", True), "lamp-bench": (3000 + 800 - 9 * 100, 800 + 9 * 200, 3000 - 9 * 300, "yes", "yes", True)}
    expect = {f"verdicts/pays:purpose:{name}/{key}": value for name, row in pays.items() for key, value in zip(("value", "friendly", "low", "answer", "atLow", "firm"), row)}
    bought = "friends/related|pilot-5|stock|"
    expect.update({
        "status": "closed", "position/cash/closing": 100000 - 7300 + 18800 + 100, "position/stock/closing": 3000 + 100, "result/net": 18800 - 3800 - 300 - 100 - 7900,
        "result/friends/deals": (800 - 200) - 7900, "result/friends/favors": 5000 + 3000 + 6 * 200 + 200 + 1400,
        "result/withoutFriends": (3 * 5000 + 3000) - (6000 + 4000 + 1000 + 6 * 300 + 300 + 1700), "verdicts/without-friends/value": 3200, "verdicts/without-friends/low": 3200,
        bought + "water|bought/units": 10, bought + "water|bought/paid": 1000, bought + "water|bought/independent": 6000, bought + "water|bought/gained": 5000, bought + "water|bought/lost": 0,
        bought + "water|bought/above": None, bought + "ice|bought/gained": 3000, bought + "wire|bought/gained": 2000, bought + "fuel|bought/gained": 1400,
        "friends/member|pilot-2|stock|ore|bought/independent": 1000, "friends/member|pilot-2|stock|ore|bought/gained": 0, "friends/member|pilot-2|stock|ore|bought/lost": 2000,
        "friends/unknown|-|stock|flask|bought/gained": 5000, "friends/related|pilot-5|plant|hauler|sold/paid": 100, "friends/related|pilot-5|plant|hauler|sold/independent": 9000,
        "friends/related|pilot-5|plant|hauler|sold/gained": 0, "friends/related|pilot-5|plant|hauler|sold/lost": 8900, "friends/related|pilot-5|plant|hauler|sold/above": 0,
        "friends/related|lantern-works|sales|lamp|sold/priced": 0, "friends/related|lantern-works|sales|lamp|sold/gained": None, "friends/related|lantern-works|sales|lamp|sold/above": 800,
        "parties/pilot-5/gained": 5000 + 3000 + 2000 + 1400, "parties/pilot-5/lost": 8900, "parties/pilot-2/lost": 2000, "members/pilot-2/lost": 2000, "members/pilot-2/gained": 0,
        "notes/related-party|related|-|pilot-5/gained": 11400, "notes/related-party|related|-|pilot-5/lost": 8900, "notes/related-party|unknown|-|-/gained": 5000,
        "favors/sold|water|aurora|tap-6/amount": 5000, "favors/sold|ice|aurora|tap-4/amount": 3000, "favors/sold|lamp|aurora|lamp-bench|False/amount": 1200,
        "favors/sold|lamp|aurora|lamp-bench|True/amount": 400, "favors/lost|lamp|aurora|lamp-bench/amount": 200, "favors/used|fuel|aurora|-/amount": 1400,
        "places/aurora/friendly": 5000 + 3000 + 1200 + 400 + 200 + 1400 + 800})
    blind = [entry("open", "open", 0, cash(100000)), buy("gas", 10, 1000, "pilot-5"), buy("crate", 10, 1000, "pilot-5"), sell("gas", 10, 5000, 1000, "guests", "tap-alone"),
             sell("crate", 5, 5000, 500, "guests", "tap-half"), count("count-cash", 7, 108000, "cr", "treasury"), count("count-crate", 7, 5, "item:crate", "aurora")]
    half = policy(7 * DAY, places=PLACES, parties=parties, purposes=[purpose(name, aim="earn") for name in ("tap-alone", "tap-half")], quotes=[ask("crate", 600, 4)])
    open_end = {
        "status": "closed", "result/net": 5000 - 1000 + 5000 - 500, "result/withoutFriends": None, "result/friends/favors": 1000, "verdicts/without-friends/value": 8500 - 1000,
        "verdicts/without-friends/friendly": None, "verdicts/without-friends/low": None, "verdicts/without-friends/answer": "yes", "verdicts/without-friends/atLow": "no",
        "verdicts/without-friends/firm": False, "verdicts/pays:purpose:tap-alone/value": 4000, "verdicts/pays:purpose:tap-alone/low": None, "verdicts/pays:purpose:tap-alone/firm": False,
        "friends/related|pilot-5|stock|gas|bought/priced": 0, "friends/related|pilot-5|stock|gas|bought/independent": None, "friends/related|pilot-5|stock|gas|bought/gained": None,
        "friends/related|pilot-5|stock|crate|bought/priced": 4, "friends/related|pilot-5|stock|crate|bought/compared": 400, "friends/related|pilot-5|stock|crate|bought/independent": 2400,
        "friends/related|pilot-5|stock|crate|bought/gained": 2000, "favors/sold|gas|aurora|tap-alone/amount": 0, "favors/sold|gas|aurora|tap-alone/unpriced/0/units": 10,
        "favors/sold|crate|aurora|tap-half/amount": 1000, "favors/sold|crate|aurora|tap-half/unpriced/0/units": 3, "places/aurora/friendly": None, "purposes/tap-half/friendly": None}
    tank = lambda key, time, item, units, price, party: entry(key, "buy", time, [mv(price, "cr", purse, f"asset:stock item={item}"), mv(units, f"item:{item}", "in:bought", "held:free")], place="aurora", party=party)
    shared = [entry("open", "open", 0, cash(100000)), tank("tank-1", DAY, "water", 6, 600, "pilot-5"), tank("tank-2", DAY + 12 * HOUR, "water", 6, 600, "pilot-5"),
              tank("tank-3", DAY, "water", 8, 800, "stray"), tank("crate-1", DAY, "ice", 5, 500, "pilot-5"),
              count("count-cash", 7, 97500, "cr", "treasury"), count("count-water", 7, 20, "item:water", "aurora"), count("count-ice", 7, 5, "item:ice", "aurora")]
    eight = policy(7 * DAY, places=PLACES, parties=parties, quotes=[ask("water", 200, 8), quote("ice", "borealis", "ask", 300, 50, 3)])
    row, other, late = "friends/related|pilot-5|stock|water|bought/", "friends/unknown|-|stock|water|bought/", "friends/related|pilot-5|stock|ice|bought/"
    once = {
        "status": "closed", "position/stock/closing": 2500, "result/net": 0, "result/friends/favors": 0, "result/withoutFriends": 0, "verdicts/without-friends/answer": "even",
        row + "units": 12, row + "paid": 1200, row + "priced": 6 + 2, row + "compared": 600 + 200, row + "independent": 8 * 200, row + "gained": 800, row + "lost": 0, row + "count": 2,
        other + "units": 8, other + "priced": 8, other + "independent": 8 * 200, other + "gained": 800, late + "units": 5, late + "priced": 0, late + "independent": None, late + "gained": None,
        "parties/pilot-5/gained": 800, "parties/pilot-5/lost": 0}
    receipt = entry("gift", "receive", HOUR, [mv(1000, "cr", "equity:contributed", "asset:stock item=water"), mv(10, "item:water", "in:given", "held:free")], place="aurora", party="pilot-5")
    given = [entry("open", "open", 0, cash(100000)), receipt, sell("water", 10, 5000, 1000, "guests", "tap-6"), count("count-cash", 7, 105000, "cr", "treasury")]
    one = policy(7 * DAY, places=PLACES, parties=parties, purposes=[purpose("tap-6", aim="earn")], quotes=[quote("water", "aurora", "ask", 600, 10, 0)])
    brought = "friends/related|pilot-5|stock|water|brought-in/"
    gift = {"result/net": 5000 - 1000, "result/friends/deals": 0, "result/friends/favors": 10 * 600 - 1000, "result/withoutFriends": 5000 - 10 * 600, "verdicts/pays:purpose:tap-6/value": 4000,
            "verdicts/pays:purpose:tap-6/friendly": 5000, "verdicts/pays:purpose:tap-6/low": 5000 - 10 * 600, "verdicts/pays:purpose:tap-6/firm": False, brought + "units": 10, brought + "paid": 1000,
            brought + "independent": 6000, brought + "gained": 5000, brought + "lost": 0, brought + "above": None, brought + "cost": None, "favors/sold|water|aurora|tap-6/amount": 5000}
    return [("", books, rules, expect), ("no-price", blind, half, open_end), ("one-ask", shared, eight, once), ("brought-in", given, one, gift)]


@case
def old_stock():
    purse, lot = "asset:cash place=treasury", "lot=ship-1"
    sale = lambda party: entry("sold", "sell", DAY, [mv(8000, "cr", "revenue:goods item=plate", purse), mv(8000, "cr", "asset:stock item=plate", "expense:goods item=plate", "allocated"),
                                                     mv(10, "item:plate", "held:free", "out:sold")], place="aurora", party=party)
    some = [entry("sold", "sell", DAY, [mv(8000, "cr", "revenue:goods item=plate", purse), mv(8000, "cr", "asset:stock item=plate", "expense:goods item=plate", "allocated"),
                                        mv(10, "item:plate", "held:free", "out:sold")], place="aurora", party="pilot-5"),
            entry("sold/r2", "sell", DAY, [mv(3200, "cr", purse, "revenue:goods item=plate"), mv(3200, "cr", "expense:goods item=plate", "asset:stock item=plate", "allocated"),
                                           mv(4, "item:plate", "out:sold", "held:free")], known=2 * DAY, corrects="sold", revision=2, place="aurora", party="pilot-5")]
    boat = entry("sold", "sell", DAY, [mv(8000, "cr", f"asset:plant item=hauler {lot}", purse), mv(1, "item:hauler", f"held:service {lot}", f"out:sold {lot}")], place="aurora", party="pilot-5")
    parties = [*PARTIES, {"id": "pilot-5", "kind": "related"}]
    rules = policy(7 * DAY, places=PLACES, parties=parties, quotes=[quote("plate", "aurora", "bid", 100, 20, 1), quote("hauler", "aurora", "bid", 1000, 1, 1)])
    opened = lambda things: entry("open", "open", 0, cash(10000) + things)
    plates, friend = stock("plate", 10, 8000, "aurora"), "friends/related|pilot-5|"
    third = lambda stays, **more: {"result/net": 0, "result/friends/deals": 0, "result/friends/stays": stays, "result/withoutFriends": -stays, "verdicts/without-friends/value": -stays,
                                   "verdicts/without-friends/answer": "no" if stays else "even", **more}
    return [("plates", [opened(plates), sale("pilot-5"), count("count-cash", 7, 18000, "cr", "treasury")], rules, third(8000 - 1000, **{
                friend + "sales|plate/cost": 8000, friend + "sales|plate/independent": 1000, friend + "sales|plate/above": 7000, friend + "sales|plate/stays": 7000})),
            ("some-come-back", [opened(plates), *some, count("count-cash", 7, 14800, "cr", "treasury"), count("count-plate", 7, 4, "item:plate", "aurora")], rules, third(6 * 800 - 6 * 100, **{
                friend + "sales|plate/cost": 4800, friend + "sales|plate/units": 6, friend + "sales|plate/stays": 4200})),
            ("hauler", [opened(ship(1, 8000)), boat, count("count-cash", 7, 18000, "cr", "treasury")], rules, third(8000 - 1000, **{
                friend + "plant|hauler/cost": 8000, friend + "plant|hauler/paid": 8000, friend + "plant|hauler/stays": 7000})),
            ("stranger", [opened(plates), sale("stray"), count("count-cash", 7, 18000, "cr", "treasury")], rules, third(0, **{
                "friends/unknown|-|sales|plate/stays": 7000, "doubts/unknown-party|-|-|-|stray/shifts/without-friends/low": -7000, "verdicts/without-friends/low": -7000}))]


@case
def after_the_end():
    purse, ship = "asset:cash place=treasury", "lot=ship:hauler-1"
    trade = lambda key, day, item, units, price, cost, party, **more: entry(key, "sell", day * DAY, [
        mv(price, "cr", f"revenue:goods item={item}", purse), mv(cost, "cr", f"asset:stock item={item}", f"expense:goods item={item}", "allocated"),
        mv(units, f"item:{item}", "held:free", "out:sold")], place="aurora", party=party, **more)
    buy = lambda key, day, item, units, price, party, **more: entry(key, "buy", day * DAY, [
        mv(price, "cr", purse, f"asset:stock item={item}"), mv(units, f"item:{item}", "in:bought", "held:free")], place="aurora", party=party, **more)
    books = [
        entry("open", "open", 0, cash(50000) + stock("plate", 10, 2500, "aurora") + [mv(2000, "cr", "equity:opening", "asset:lent lot=note-1 party=kestrel"),
                                                                                       mv(3000, "cr", "liability:borrowed lot=note-2 party=vega", "asset:cash place=treasury")] + [
            mv(8000, "cr", "equity:opening", f"asset:plant item=hauler {ship} place=aurora"), mv(1, "item:hauler", "in:opening place=aurora", f"held:service {ship} place=aurora")]),
        trade("sold", 2, "plate", 4, 2000, 1000, "vega"), buy("bought", 3, "crate", 5, 1500, "kestrel"),
        entry("raid", "lose", 8 * DAY, [mv(8000, "cr", f"asset:plant item=hauler {ship}", f"expense:loss:raid item=hauler {ship}"), mv(1, "item:hauler", f"held:service {ship}", f"out:lost {ship}")], place="aurora"),
        entry("repaid", "receive", 8 * DAY, [mv(2000, "cr", "asset:lent lot=note-1 party=kestrel", purse)]),
        entry("paid-back", "pay", 8 * DAY, [mv(3000, "cr", purse, "liability:borrowed lot=note-2 party=vega")]),
        buy("bought-back", 8, "plate", 4, 2100, "vega"), trade("sold-back", 8, "crate", 5, 1500, 1500, "kestrel"),
        entry("meal", "pay", 8 * DAY, [mv(50, "cr", purse, "expense:supplies")], place="aurora"),
        entry("late", "pay", 8 * DAY, [mv(70, "cr", purse, "expense:supplies")], known=10 * DAY, place="aurora")]
    rules = policy(7 * DAY, known=9 * DAY, places=PLACES, parties=PARTIES)
    expect = {
        "result/net": 2000 - 1000, "position/cash/closing": 50000 + 3000 + 2000 - 1500, "position/borrowings/closing": 3000,
        "notes/after-the-period|asset-lost|-|-/amount": 8000, "notes/after-the-period|loan-repaid|-|-/amount": 2000 + 3000, "notes/after-the-period|loan-repaid|-|-/count": 2, "notes/after-the-period|came-back|-|-/amount": 2100,
        "notes/after-the-period|went-back|-|-/amount": 1500 + 1500, "notes/after-the-period|other|-|-/amount": 50, "notes/after-the-period|other|-|-/count": 1,
        "notes/known-later|-|-|-/amount": 70, "notes/round-trip|undone-after-the-end|stock|vega/amount": 4, "notes/round-trip|undone-after-the-end|stock|vega/change": 1000 - 2000}
    return [("", books, rules, expect)]


@case
def members():
    purse, plate = "asset:cash place=treasury", "asset:stock item=plate place=borealis"
    act = lambda key, hours, pilot, aim: entry(key, "work", 6 * DAY, [mv(hours * HOUR, "ms", "time:available", "time:work")], actor=pilot, purpose=aim)
    books = [
        entry("open", "open", 0, cash(10000) + stock("plate", 20, 3000, "borealis")),
        entry("pay-in", "receive", DAY, [mv(4000, "cr", "equity:contributed party=pilot-1", purse)]),
        entry("draw-1", "pay", DAY, [mv(1000, "cr", purse, "equity:distributed party=pilot-1")]),
        entry("draw-2", "pay", DAY, [mv(2500, "cr", purse, "equity:distributed party=pilot-2")]),
        entry("wage", "pay", 2 * DAY, [mv(1200, "cr", "liability:payable party=pilot-1", "expense:labor party=pilot-1", "agreed"),
                                       mv(1200, "cr", purse, "liability:payable party=pilot-1")]),
        entry("ship", "buy", 2 * DAY, [mv(8000, "cr", purse, "asset:plant item=lamp lot=ship:lamp-1 place=hold:lamp"),
                                       mv(1, "item:lamp", "in:bought place=hold:lamp lot=ship:lamp-1", "held:service place=hold:lamp lot=ship:lamp-1")]),
        entry("tenth", "sell", 3 * DAY, [mv(6000, "cr", "revenue:service party=vega", "asset:cash place=pilot-2"),
                                         mv(600, "cr", "liability:payable party=pilot-2", "expense:labor party=pilot-2", "agreed")], actor="pilot-2", purpose="escort"),
        entry("leave", "move", 3 * DAY, [mv(20, "item:plate", "held:free", "held:away party=pilot-5")], place="borealis"),
        act("work-1", 40, "pilot-1", "guard"), act("work-2", 6, "pilot-2", "escort"),
        count("count-treasury", 7, 1300, "cr", "treasury"), count("count-wallet", 7, 6000, "cr", "pilot-2"), count("count-lamp", 7, 1, "item:lamp", "hold:lamp", lot="ship:lamp-1")]
    places = [*PLACES, {"id": "pilot-1", "parent": None, "kind": "wallet"}, {"id": "hold:lamp", "parent": "pilot-1", "kind": "ship"}, {"id": "pilot-2", "parent": None, "kind": "wallet"}]
    parties = [*PARTIES, {"id": "pilot-1", "kind": "member"}, {"id": "pilot-2", "kind": "member"}, {"id": "pilot-5", "kind": "related"}]
    rules = policy(7 * DAY, materiality="200", places=places, parties=parties, purposes=[purpose("guard", aim="earn"), purpose("escort", aim="earn")])
    expect = {
        "status": "provisional", "trust/pilot-5/owes/stock/amount": 3000, "trust/pilot-5/owes/stock/came": 0, "trust/pilot-5/rest": 3000, "trust/pilot-5/paidIn": 0,
        "doubts/friend-owes|-|-|-|pilot-5/amount": 3000, "doubts/friend-owes|-|-|-|pilot-5/why": "amount", "verdicts/solvent/value": 7300 + 3000 + 8000 - 600,
        "verdicts/solvent/low": 7300 + 8000 - 600 - 3000, "trust/pilot-1/paidIn": 4000 - 1000, "members/pilot-1/paidIn": 4000, "members/pilot-1/takenOut": 1000, "members/pilot-1/net": 3000, "members/pilot-1/paidForWork": 1200,
        "members/pilot-1/owed": 0, "members/pilot-1/holds": 8000, "members/pilot-1/purposes/0": "guard", "members/pilot-2/paidIn": 0, "members/pilot-2/takenOut": 2500,
        "members/pilot-2/net": -2500, "members/pilot-2/paidForWork": 600, "members/pilot-2/owed": 600, "members/pilot-2/holds": 6000, "members/pilot-2/purposes/0": "escort",
        "hours/pilot-1/working": 40 * HOUR, "hours/pilot-2/working": 6 * HOUR, "hours/pilot-1/notRecorded": 128 * HOUR, "performance/labor/amount": 1800, "result/net": 4200,
        "position/payables/closing": 600, "position/stock/closing": 3000, "position/stock/within/with-others/amount": 3000,
        "position/stock/within/undesignated/amount": 0, "resources/plate|borealis/states/free": 0, "resources/plate|borealis/states/away": 20,
        "resources/plate|borealis/aside/units": 20, "notes/with-others|-|-|pilot-5/amount": 20, "notes/with-others|-|-|pilot-5/oldestMs": 3 * DAY,
        "position/plant/within/in-service/amount": 8000, "notes/without-wear|-|plant|-/amount": 8000, "notes/without-wear|-|plant|-/names/0": "ship:lamp-1",
        "notes/without-wear|-|plant|-/oldestMs": 2 * DAY, "notes/falls-due|no-date|-|-/amount": 600, "verdicts/pays:purpose:guard/answer": "no", "verdicts/pays:purpose:guard/bar": 0,
        "verdicts/pays:purpose:escort/answer": "yes", "verdicts/pays:purpose:escort/value": 5400, "lists/equipment/says": "listed", "lists/boundary/notes": 0}
    return [("", books, rules, expect)]


@case
def one_night():
    purse, late, owed = "asset:cash place=treasury", 7 * DAY - HOUR, "liability:borrowed lot=loan-1 party=kestrel"
    first = entry("open", "open", 0, [*cash(10000), mv(30000, "cr", owed, "equity:opening")])
    seen = lambda amount: count("count-cash", 7, amount, "cr", "treasury")
    came = lambda source, party, into=purse: entry("in", "collect", late, [mv(50000, "cr", source, into)], party=party, lot="bill-1", place="aurora")
    ship = entry("in", "receive", late, [mv(50000, "cr", "equity:contributed party=pilot-5", "asset:plant item=hauler"), mv(1, "item:hauler", "in:given", "held:service")], place="aurora", lot="ship-1", party="pilot-5")
    out = entry("out", "pay", 3 * DAY, [mv(4000, "cr", purse, "equity:distributed")], party="pilot-7")
    again = entry("back", "receive", 4 * DAY, [mv(6000, "cr", "equity:contributed", purse)], party="pilot-7")
    parties = [*PARTIES, {"id": "pilot-7", "kind": "member"}, {"id": "pilot-5", "kind": "related"}, {"id": "lantern", "kind": "self"}]
    rules = lambda **more: policy(7 * DAY, places=PLACES, parties=parties, materiality="100000", **more)
    row = lambda party, kind, **fields: {f"trust/{party}/kind": kind, **{f"trust/{party}/{key}": value for key, value in fields.items()}}
    goes = lambda kind, party, low, debts, amount=50000: {f"doubts/{kind}|-|-|-|{party}/amount": amount, f"doubts/{kind}|-|-|-|{party}/shifts/solvent/low": -amount, "verdicts/solvent/value": 30000,
                                                          "verdicts/solvent/low": low, "verdicts/pays-debts/low": debts}
    joins = [first, came("equity:contributed", "pilot-7"), seen(60000)]
    joined = {"status": "provisional", **goes("paid-in-lately", "pilot-7", 10000 - 30000, 10000 - 30000), **row("pilot-7", "member", paidIn=50000, paidInMoney=50000, paidAbove=0, rest=0),
              "doubts/paid-in-lately|-|-|-|pilot-7/why": "turns", "verdicts/pays-debts/value": 30000, "verdicts/earned/firm": True}
    cover = {**goes("friend-paid", "pilot-5", 10000 - 30000, 10000 - 30000), **row("pilot-5", "related", paidIn=0, paidAbove=50000, paidAboveMoney=50000),
             "verdicts/earned/value": 50000, "verdicts/earned/low": 50000, "result/withoutFriends": 0}
    vow = {**row("pilot-5", "related", paidIn=0, paidAbove=0, rest=50000), "trust/pilot-5/unpaid/0/line": "support", "trust/pilot-5/unpaid/0/amount": 50000, "trust/pilot-5/unpaid/0/fair": 50000,
           "verdicts/earned/value": 50000, "verdicts/earned/low": 0, "verdicts/solvent/low": 10000 - 30000, "doubts/friend-paid|-|-|-|pilot-5": None}
    return [("joins", joins, rules(), joined), ("short-limit", joins, rules(limits={"idleMs": str(HOUR // 60)}), joined),
            ("owner", [first, came("equity:contributed", "lantern"), seen(60000)], rules(), {**goes("paid-in-lately", "lantern", 10000 - 30000, 10000 - 30000), **row("lantern", "self", paidIn=50000)}),
            ("insurance", [first, came("revenue:recovery", "pilot-5"), seen(60000)], rules(), cover),
            ("stranger", [first, came("revenue:grant", "stranger-1"), seen(60000)], rules(), {**row("stranger-1", "unknown", paidIn=0, paidAbove=50000), "doubts/unknown-party|-|-|-|stranger-1/shifts/solvent/low": -50000,
                                                                                              "verdicts/solvent/low": 10000 - 30000, "verdicts/pays-debts/low": 10000 - 30000}),
            ("brings-a-ship", [first, ship, seen(10000)], rules(), {**goes("friend-paid", "pilot-5", 10000 - 30000, 10000 - 30000), **row("pilot-5", "related", paidIn=50000, paidInMoney=0), "verdicts/pays-debts/value": 10000 - 30000}),
            ("promise", [first, came("revenue:support", "pilot-5", "asset:receivable"), seen(10000)], rules(), vow),
            ("in-and-out", [first, out, again, seen(12000)], rules(), {**row("pilot-7", "member", paidIn=6000), "verdicts/solvent/value": 12000 - 30000, "verdicts/solvent/low": 12000 - 30000 - 6000})]


@case
def shares_of_others():
    register = lambda units, name, party: mv(units, name, "holder:outstanding", f"holder:register party={party}")
    fund = entry("fund", "fund", DAY, [
        mv(9100, "cr", "equity:contributed party=pilot-1", "asset:cash place=treasury"), register(70, "share:lantern", "pilot-1"),
        mv(3900, "cr", "equity:contributed party=vega", "asset:cash place=treasury"), register(30, "share:lantern", "vega")])
    founders = entry("founders", "fund", 2 * DAY, [register(10, "share:founders", "pilot-1")])
    nobody = entry("nobody", "fund", 2 * DAY, [mv(20, "share:lantern", "holder:outstanding", "holder:register")])
    raid = entry("raid", "lose", 3 * DAY, [mv(14000, "cr", "liability:payable party=kestrel", "expense:loss")])
    parties = [{"id": "pilot-1", "kind": "member"}, {"id": "vega", "kind": "related"}, {"id": "kestrel", "kind": "independent"}]
    rules = policy(7 * DAY, places=PLACES, parties=parties)
    shown = lambda **fields: {f"outsiders/{key}": value for key, value in fields.items()}
    return [("one-class", [fund], rules, shown(netAssets=13000, unit="share:lantern", shares=100, held=30, amount=13000 * 30 // 100)),
            ("two-classes", [fund, founders], rules, shown(netAssets=13000, unit=None, shares=None, held=None, amount=None)),
            ("holder-unknown", [fund, nobody], rules, shown(netAssets=13000, unit=None, shares=None, held=None, amount=None)),
            ("in-debt", [fund, raid], rules, shown(netAssets=13000 - 14000, unit="share:lantern", shares=100, held=30, amount=0))]


@case
def no_record():
    purse = "asset:cash place=treasury"
    buy = entry("buy", "buy", DAY, [mv(8000, "cr", purse, "asset:stock item=plate"), mv(10, "item:plate", "in:bought", "held:free")], place="aurora", party="vega")
    said = entry("sell", "sell", 2 * DAY, [
        mv(20000, "cr", "revenue:goods item=plate", purse, "asserted"), mv(8000, "cr", "asset:stock item=plate", "expense:goods item=plate", "allocated"),
        mv(10, "item:plate", "held:free", "out:sold", "asserted")], evidence=[], place="aurora", party="kestrel")
    berth = lambda key, time, into: entry(key, "serve", time, [mv(5000, "cr", "revenue:service", into)], evidence=["receipt-1"], lot="berth-1", party="vega", place="aurora")
    rents = lambda into: [berth("rent-1", 2 * DAY, into), berth("rent-2", 2 * DAY + 60000, into), {**berth("rent-3", 3 * DAY, into), "at": {"lot": "berth-1", "party": "kestrel", "place": "aurora"}}]
    rules = policy(7 * DAY, places=PLACES, parties=PARTIES, materiality="100000")
    return [("sale", [entry("open", "open", 0, cash(100000)), buy, said, count("count-cash", 7, 100000 - 8000 + 20000, "cr", "treasury")], rules, {
                "status": "provisional", "verdicts/earned/value": 12000, "verdicts/earned/low": 0, "verdicts/earned/high": 12000, "verdicts/earned/firm": False,
                "doubts/asserted|-|-|-|-|-/shifts/earned/low": -12000, "doubts/asserted|-|-|-|-|-/shifts/earned/high": 0, "doubts/asserted|-|-|-|-|-/count": 1,
                "doubts/asserted|-|-|-|-|-/amount": 20000, "doubts/no-evidence|-|-|-|-|-": None}),
            ("one-receipt-twice-on-credit", [entry("open", "open", 0, cash(100000)), *rents("asset:receivable"), count("count-cash", 7, 100000, "cr", "treasury")], rules, {
                "verdicts/earned/value": 15000, "verdicts/earned/low": 0, "doubts/suspected-repeat|-|-|-|-|-/amount": 5000, "doubts/outsider-owes|-|-|-|vega/amount": 10000, "doubts/outsider-owes|-|-|-|kestrel/amount": 5000}),
            ("one-receipt-twice", [entry("open", "open", 0, cash(100000)), *rents(purse), count("count-cash", 7, 100000 + 15000, "cr", "treasury")], rules, {
                "verdicts/earned/value": 15000, "verdicts/earned/low": 10000, "doubts/suspected-repeat|-|-|-|-|-/amount": 5000, "doubts/suspected-repeat|-|-|-|-|-/count": 1,
                "doubts/suspected-repeat|-|-|-|-|-/entries/0": "rent-2", "notes/suspected-repeat|-|-|-/count": 1})]


@case
def worst_of_both():
    purse, claim = "asset:cash place=treasury", "asset:receivable lot=claim-1"
    friend, shop = [*PARTIES, {"id": "pilot-5", "kind": "related"}], [purpose("shop", aim="earn")]

    def sold(key, item, units, price, cost, into=purse, **more):
        return entry(key, "sell", more.pop("at", DAY), [mv(price, "cr", f"revenue:goods item={item}", into), mv(cost, "cr", f"asset:stock item={item}", f"expense:goods item={item}", "allocated"),
                                                        mv(units, f"item:{item}", "held:free", "out:sold")], place="aurora", party="pilot-5", **{"purpose": "shop", **more})

    def bought(key, hour, units, price, wanted):
        return entry(key, "buy", hour * DAY // 24, [mv(price, "cr", purse, "asset:stock item=water"), mv(units, "item:water", "in:bought", "held:free")], place="aurora", party="vega", purpose=wanted)

    crates = [entry("open", "open", 0, cash(100000) + stock("crate", 10, 8000, "aurora"))]
    plates = [entry("open", "open", 0, cash(100000) + stock("plate", 10, 5000, "aurora"))]
    void = entry("s/r2", "sell", DAY, [mv(4000, "cr", purse, "revenue:goods item=plate"), mv(2000, "cr", "expense:goods item=plate", "asset:stock item=plate", "allocated"), mv(4, "item:plate", "out:sold", "held:free")],
                 known=2 * DAY, evidence=[], corrects="s", revision=2, place="aurora", party="pilot-5", purpose="shop")
    counted = lambda amount: count("count-cash", 7, amount, "cr", "treasury")
    rules = lambda **more: policy(7 * DAY, places=PLACES, parties=friend, **{"purposes": shop, **more})
    pays, bare = "verdicts/pays:purpose:shop/", "doubts/no-evidence|-|-|shop/shifts/"
    return [
        ("shown", [*crates, sold("s", "crate", 10, 15200, 8000), counted(115200)], rules(), {
            pays + "value": 15200 - 8000, pays + "friendly": 15200, pays + "low": 0 - 8000, pays + "high": 7200, "verdicts/earned/low": 7200, "verdicts/solvent/low": 115200 - 15200}),
        ("no-record", [*crates, sold("s", "crate", 10, 15200, 8000, evidence=[]), counted(115200)], rules(), {
            pays + "value": 7200, pays + "low": -8000, pays + "high": 7200, bare + "pays:purpose:shop": None, "verdicts/earned/low": 0, bare + "earned/low": -7200,
            "verdicts/solvent/low": 115200 - 15200, bare + "solvent": None, "doubts/no-evidence|-|-|shop/amount": 15200, "doubts/friend-paid|-|-|-|pilot-5/amount": 15200}),
        ("no-time", [*crates, sold("s", "crate", 10, 15200, 8000, at=None, seen=3 * DAY, known=3 * DAY)], rules(), {
            pays + "value": 0, pays + "low": 7200 - 15200, pays + "high": 7200, "doubts/no-clock|-|-|shop/shifts/pays:purpose:shop/low": -8000, "doubts/no-clock|-|-|shop/shifts/pays:purpose:shop/high": 7200}),
        ("typed-away", [*plates, sold("s", "plate", 4, 4000, 2000), void], rules(quotes=[quote("plate", "aurora", "bid", 400, 10, 1)]), {
            pays + "value": 0, pays + "low": 4 * 400 - 2000, pays + "high": 4000 - 2000, bare + "pays:purpose:shop/low": 2000 - (4000 - 1600), bare + "pays:purpose:shop/high": 2000}),
        ("no-purpose", [entry("open", "open", 0, cash(100000)), bought("a", 1, 10, 4000, "shop"), bought("b", 2, 10, 4000, "order-1"), sold("s", "water", 20, 12000, 8000, purpose=None)],
         rules(purposes=[*shop, purpose("order-1", level="order", aim="earn")]), {
            pays + "value": 0, pays + "low": 6000 - 4000 - 6000, pays + "high": 6000 - 4000, "verdicts/pays:purpose:order-1/low": -4000, "verdicts/pays:purpose:order-1/high": 2000,
            "doubts/no-purpose|-|-|shop/shifts/pays:purpose:shop/low": -4000}),
        ("on-credit", [*crates, sold("s", "crate", 10, 20000, 8000, claim, evidence=[]), counted(100000)], rules(), {
            "verdicts/earned/value": 12000, "verdicts/earned/low": 12000 - 20000, bare + "earned": None, "verdicts/solvent/value": 120000, "verdicts/solvent/low": 120000 - 20000, bare + "solvent": None,
            pays + "low": -8000, "doubts/friend-owes|-|-|-|pilot-5/amount": 20000}),
        ("paid-in", [entry("open", "open", 0, cash(100000)), entry("gift", "fund", DAY, [mv(50000, "cr", "equity:contributed", purse)], evidence=[], party="pilot-5"), counted(150000)], rules(purposes=[]), {
            "verdicts/solvent/value": 150000, "verdicts/solvent/low": 100000, "verdicts/pays-debts/low": 100000, "doubts/no-evidence|-|-|-/shifts/solvent": None, "doubts/friend-paid|-|-|-|pilot-5/amount": 50000})]


@case
def half_returned():
    purse, claim, goods = "asset:cash place=treasury", "asset:receivable lot=claim-1", "asset:stock item=crate"
    friend = [*PARTIES, {"id": "pilot-5", "kind": "related"}]

    def sold(price, into):
        return entry("s", "sell", DAY, [mv(price, "cr", "revenue:goods item=crate", into), mv(8000, "cr", goods, "expense:goods item=crate", "allocated"), mv(10, "item:crate", "held:free", "out:sold")],
                     place="aurora", party="pilot-5", purpose="shop")

    def undone(units, price, into):
        cost = units * 800
        return entry("s/r2", "sell", DAY, [
            mv(price, "cr", into, "revenue:goods item=crate"), mv(cost, "cr", "expense:goods item=crate", goods, "allocated"), mv(units, "item:crate", "out:sold", "held:free"),
            mv(price, "cr", "liability:borrowed lot=s", into), mv(cost, "cr", goods, f"{goods} lot=s", "allocated"), mv(units, "item:crate", "held:free", "held:away lot=s")],
            known=3 * DAY, evidence=["b", "proof-b"], corrects="s", revision=2, place="aurora", party="pilot-5", purpose="shop")

    def back(units, kind, *settled):
        return entry("b", kind, 3 * DAY, [mv(units * 800, "cr", f"{goods} lot=s", goods, "allocated"), mv(units, "item:crate", "held:away lot=s", "held:free"),
                                          *(mv(amount, "cr", source, "liability:borrowed lot=s") for amount, source in settled)], place="aurora", party="pilot-5", purpose="shop")

    def week(rows, coins, crates, **expect):
        books = [entry("open", "open", 0, cash(100000) + stock("crate", 10, 8000, "aurora")), *rows, count("count-cash", 7, coins, "cr", "treasury"), count("count-crate", 7, crates, "item:crate", "aurora")]
        return books, policy(7 * DAY, places=PLACES, parties=friend, purposes=[purpose("shop", aim="earn")], quotes=[quote("crate", "aurora", "bid", 300, 10, 0)]), expect["numbers"]

    pays, owes = "verdicts/pays:purpose:shop/", "doubts/friend-owes|-|-|-|pilot-5/"
    return [
        ("paid-in-cash", *week([sold(8000, purse), undone(5, 4000, purse), back(5, "buy", (4000, purse))], 104000, 5, numbers={
            pays + "value": 0, pays + "friendly": 4000 - 5 * 300, pays + "low": 1500 - 4000, "verdicts/earned/low": 0})),
        ("on-credit", *week([sold(8000, claim), undone(5, 4000, claim), back(5, "buy", (4000, purse))], 96000, 5, numbers={
            pays + "value": 0, pays + "low": -8000, "verdicts/earned/low": -8000, owes + "amount": 8000, "position/receivables/closing": 8000, "position/borrowings/closing": 0,
            "trust/pilot-5/unpaid/0/line": "sales", "trust/pilot-5/unpaid/0/amount": 4000, "trust/pilot-5/unpaid/1/line": "uncollectible", "trust/pilot-5/unpaid/1/amount": 4000})),
        ("as-a-gift", *week([sold(8000, claim), undone(10, 8000, claim), back(10, "gift", (8000, "equity:contributed"))], 100000, 10, numbers={
            pays + "value": 0, pays + "low": 0, pays + "answer": "quiet", "verdicts/earned/low": 0, owes + "amount": 8000, "trust/pilot-5/paidIn": 0, "trust/pilot-5/rest": 8000})),
        ("for-less", *week([sold(10000, claim), undone(10, 10000, claim), back(10, "buy", (6000, purse), (4000, "revenue:gain item=crate"))], 94000, 10, numbers={
            "result/net": 4000, "verdicts/earned/low": 4000 - 10000, pays + "value": 4000, pays + "friendly": 4000, pays + "low": -6000, owes + "amount": 10000, "trust/pilot-5/paidAbove": 0,
            "trust/pilot-5/unpaid/0/line": "disposal-gains", "trust/pilot-5/unpaid/0/amount": 4000, "trust/pilot-5/unpaid/0/fair": 0,
            "trust/pilot-5/unpaid/1/line": "uncollectible", "trust/pilot-5/unpaid/1/amount": 6000, "trust/pilot-5/unpaid/1/fair": 6000}))]


@case
def sold_back():
    purse, claim, goods, pays = "asset:cash place=treasury", "asset:receivable lot=claim-1", "asset:stock item=crate", "verdicts/pays:purpose:shop/"

    def trip(party, spent, into=purse):
        about = {"place": "aurora", "party": party, "purpose": "shop"}
        return [entry("s", "sell", DAY, [mv(10000, "cr", "revenue:goods item=crate", into), mv(8000, "cr", goods, "expense:goods item=crate", "allocated"), mv(10, "item:crate", "held:free", "out:sold")], **about),
                entry("s/r2", "sell", DAY, [mv(10000, "cr", into, "revenue:goods item=crate"), mv(8000, "cr", "expense:goods item=crate", goods, "allocated"), mv(10, "item:crate", "out:sold", "held:free"),
                                            mv(10000, "cr", "liability:borrowed lot=s", into), mv(8000, "cr", goods, f"{goods} lot=s", "allocated"), mv(10, "item:crate", "held:free", "held:away lot=s")],
                      known=3 * DAY, evidence=["b", "proof-b"], corrects="s", revision=2, **about),
                entry("b", "buy", 3 * DAY, [mv(8000, "cr", f"{goods} lot=s", goods, "allocated"), mv(10, "item:crate", "held:away lot=s", "held:free"), mv(spent, "cr", purse, "liability:borrowed lot=s"),
                                            *([mv(10000 - spent, "cr", "revenue:gain item=crate", "liability:borrowed lot=s")] if spent < 10000 else [])], **about)]

    def week(party, spent, *more, into=purse, cutoff=7 * DAY, coins=101000, **expect):
        books = [entry("open", "open", 0, cash(100000) + stock("crate", 10, 8000, "aurora") + stock("water", 10, 3000, "aurora")),
                 entry("guest", "sell", 2 * DAY, [mv(1000, "cr", "revenue:goods item=water", purse), mv(3000, "cr", "asset:stock item=water", "expense:goods item=water", "allocated"), mv(10, "item:water", "held:free", "out:sold")],
                       place="aurora", party="vega", purpose="shop"),
                 *trip(party, spent, into), *more, count("count-cash", 7, coins + (10000 if into == purse else 0) - spent, "cr", "treasury"), count("count-crate", 7, 10, "item:crate", "aurora"), count("count-water", 7, 0, "item:water", "aurora")]
        return books, policy(7 * DAY, known=cutoff, places=PLACES, parties=[*PARTIES, {"id": "pilot-5", "kind": "related"}], purposes=[purpose("shop", aim="earn")], quotes=[quote("crate", "aurora", "bid", 900, 10, 7)]), expect["numbers"]

    paid = entry("paid", "collect", 8 * DAY, [mv(10000, "cr", claim, purse)], party="pilot-5", purpose="shop")
    return [
        ("a-friend", *week("pilot-5", 6000, numbers={
            "result/net": 1000 - 3000 + 4000, "result/withoutFriends": -2000, pays + "value": 2000, pays + "friendly": 4000, pays + "low": -2000, pays + "answer": "yes", pays + "firm": False,
            "friends/related|pilot-5|disposal-gains|crate/paid": 4000, "friends/related|pilot-5|disposal-gains|crate/above": 4000, "friends/related|pilot-5|disposal-gains|crate/units": None,
            "doubts/friend-paid|-|-|-|pilot-5/amount": 4000, "trust/pilot-5/paidAbove": 4000, "trust/pilot-5/paidAboveMoney": 4000, "verdicts/solvent/value": 113000, "verdicts/solvent/low": 109000})),
        ("same-price", *week("pilot-5", 10000, numbers={"result/net": -2000, pays + "value": -2000, pays + "low": -2000, pays + "high": -2000, "verdicts/solvent/value": 109000, "verdicts/solvent/low": 109000})),
        ("a-stranger", *week("stranger-1", 6000, numbers={
            pays + "value": 2000, pays + "friendly": 0, pays + "low": -2000, "doubts/unknown-party|-|-|-|stranger-1/shifts/pays:purpose:shop/low": -4000, "verdicts/solvent/low": 109000})),
        ("somebody-independent", *week("vega", 6000, numbers={pays + "value": 2000, pays + "friendly": 0, pays + "low": 2000, "verdicts/without-friends/value": 2000, "verdicts/solvent/low": 113000})),
        ("paid-after-the-end", *week("pilot-5", 6000, paid, into=claim, cutoff=9 * DAY, numbers={
            pays + "low": -2000, "trust/pilot-5/rest": 0, "trust/pilot-5/paidAbove": 4000, "trust/pilot-5/paidAboveMoney": 0, "verdicts/solvent/value": 113000, "verdicts/solvent/low": 109000}))]


@case
def never_counted():
    def week(evidence, **more):
        books = [entry("open", "open", 0, cash(100000) + stock("plate", 10, 8000, "aurora")), entry("s", "sell", DAY, [
            mv(6000, "cr", "revenue:goods item=plate", "asset:cash place=treasury"), mv(4000, "cr", "asset:stock item=plate", "expense:goods item=plate", "allocated"), mv(5, "item:plate", "held:free", "out:sold")],
            evidence=evidence, place="aurora", party="vega")]
        return books, policy(7 * DAY, places=PLACES, parties=PARTIES), {"verdicts/earned/value": 2000, "verdicts/earned/low": -108000, "verdicts/solvent/value": 110000, "verdicts/solvent/low": 0, **more}

    mine = "doubts/no-evidence|-|-|-/shifts/"
    return [("shown", *week(["proof-s"], **{"doubts/uncounted|treasury|-|-/shifts/earned/low": -106000, "doubts/uncounted|aurora|plate|-/shifts/earned/low": -4000})),
            ("no-record", *week([], **{mine + "earned/low": -2000, mine + "earned/takes/0/amount": 6000, mine + "earned/takes/1/amount": -4000, mine + "solvent/low": -2000,
                                       "things/t1/line": "cash", "things/t1/amount": 106000, "things/t2/line": "stock", "things/t2/amount": 4000}))]


@case
def paid_by_the_cutoff():
    purse, parties = "asset:cash place=treasury", [*PARTIES, {"id": "pilot-5", "kind": "related"}]
    vega = {"lot": "bill-1", "party": "vega"}
    sold = [entry("open", "open", 0, cash(100000) + stock("plate", 10, 8000, "aurora")),
            entry("sell", "sell", DAY, [mv(20000, "cr", "revenue:goods item=plate", "asset:receivable"), mv(8000, "cr", "asset:stock item=plate lot=-", "expense:goods item=plate", "allocated"),
                                        mv(10, "item:plate", "held:free lot=-", "out:sold")], place="aurora", **vega),
            count("count-cash", 14, 100000, "cr", "treasury")]
    paid = lambda **more: entry("paid", "receive", 15 * DAY, [mv(15000, "cr", "asset:receivable", purse)], **vega, **more)
    lent = entry("lent", "lend", 15 * DAY, [mv(15000, "cr", purse, "asset:lent")], lot="loan-1", party="vega")
    rules = policy(14 * DAY, known=16 * DAY, start=7 * DAY, places=PLACES, parties=parties)
    row, doubt = "open/owed-to-us|receivables|bill-1|vega/", "doubts/sits-still|-|-|-|vega|bill-1/"
    waits = lambda came: {"position/receivables/closing": 20000, row + "amount": 20000, row + "came": came, row + "pastAmount": 20000 - came, row + "past": True,
                          doubt + "amount": 20000 - came, "verdicts/earned/value": 0, "verdicts/earned/low": came - 20000, "verdicts/solvent/value": 120000,
                          "verdicts/solvent/low": 100000 + came, "verdicts/pays-debts/value": 100000}
    ship = "asset:plant item=hauler lot=ship-1"
    friend = {"lot": "bill-1", "party": "pilot-5"}
    dear = [entry("open", "open", 0, cash(10000) + [mv(8000, "cr", "equity:opening", ship + " place=aurora"), mv(1, "item:hauler", "in:opening lot=ship-1 place=aurora", "held:service lot=ship-1 place=aurora"),
                                                    mv(30000, "cr", "liability:borrowed lot=loan-1 party=kestrel", "equity:opening")]),
            entry("sell", "sell", 7 * DAY - HOUR, [mv(8000, "cr", ship, "asset:receivable"), mv(42000, "cr", "revenue:gain item=hauler lot=ship-1", "asset:receivable"),
                                                   mv(1, "item:hauler", "held:service lot=ship-1", "out:sold lot=ship-1")], place="aurora", **friend),
            entry("paid", "receive", 7 * DAY + HOUR, [mv(50000, "cr", "asset:receivable", purse)], **friend), count("count-cash", 7, 10000, "cr", "treasury")]
    asked = policy(7 * DAY, known=8 * DAY, places=PLACES, parties=parties, quotes=[quote("hauler", "aurora", "bid", 9000, 1, 7)])
    owes = "trust/pilot-5/"
    return [("part", [*sold, paid()], rules, waits(15000)), ("only-said", [*sold, paid(evidence=[])], rules, waits(0)), ("lent-again", [*sold, paid(), lent], rules, waits(0)),
            ("dear-ship", dear, asked, {
                owes + "owes/receivables/amount": 50000, owes + "owes/receivables/came": 50000, owes + "rest": 0, owes + "paidAbove": 50000 - 9000, owes + "paidAboveMoney": 0,
                "doubts/friend-paid|-|-|-|pilot-5/amount": 41000, "doubts/friend-owes|-|-|-|pilot-5": None, "result/withoutFriends": 42000 - 42000, "verdicts/pays:place:aurora/low": 42000 - 41000,
                "verdicts/earned/value": 42000, "verdicts/earned/low": 42000, "verdicts/solvent/value": 10000 + 50000 - 30000, "verdicts/solvent/low": 30000 - 41000,
                "verdicts/pays-debts/value": -20000, "verdicts/pays-debts/low": -20000})]


@case
def fleet_list():
    first = entry("open", "open", 0, cash(10000) + ship(1, 8000) + ship(2, 8000) + ship(3, 8000))
    named = [count(f"list-{n}", 7, 1, "item:hauler", "aurora", lot=f"ship-{n}") for n in (1, 2)]
    gone = entry("list-3", "count", 7 * DAY, [mv(1, "count", "memo:contra", "memo:counted"), mv(1, "item:hauler", "held:service", "out:missing", "unexplained"),
                                              mv(8000, "cr", "asset:plant", "equity:unidentified", "unexplained")], place="aurora", item="hauler", lot="ship-3")
    purse, rules = count("count-cash", 7, 10000, "cr", "treasury"), policy(7 * DAY, places=PLACES, parties=PARTIES)
    seen = lambda number, **fields: {f"counts/item:hauler|aurora|ship-{number}|in-service/{key}": value for key, value in fields.items()}
    return [("nobody-looked", [first, purse], rules, {
                "position/plant/closing": 24000, "notes/count|missing/amount": 24000, "notes/count|missing/count": 3, **seen(1, books=1, counted=None, state="missing"),
                "doubts/uncounted|aurora|hauler|-|-|ship-1/amount": 1, "doubts/uncounted|aurora|hauler|-|-|ship-1/worth": 8000, "doubts/uncounted|aurora|hauler|-|-|ship-1/lines/0/line": "plant",
                "verdicts/solvent/value": 34000, "verdicts/solvent/low": 10000, "verdicts/solvent/high": 34000, "verdicts/earned/low": -24000, "verdicts/earned/high": 0}),
            ("one-is-gone", [first, *named, gone, purse], rules, {
                "position/plant/closing": 16000, "equity/unidentified/amount": -8000, **seen(1, books=1, counted=1, difference=0, state="agrees"),
                **seen(3, books=0, counted=0, difference=-1, state="differs"), "notes/count|missing": None, "verdicts/solvent/value": 26000, "verdicts/solvent/low": 26000,
                "verdicts/solvent/high": 34000, "verdicts/earned/value": 0, "verdicts/earned/low": -8000})]


@case
def typed_count():
    first, rules = entry("open", "open", 0, cash(10000)), policy(7 * DAY, places=PLACES, parties=PARTIES)
    typed = count("typed", 7, 10000, "cr", "treasury", evidence=[])
    unsure = {"verdicts/solvent/value": 10000, "verdicts/solvent/low": 0, "verdicts/solvent/high": 10000, "verdicts/pays-debts/low": 0, "status": "provisional"}
    return [("alone", [first, typed], rules, {**unsure, "counts/cr|treasury/state": "missing", "counts/cr|treasury/counted": None, "counts/cr|treasury/entries/0": "typed",
                                              "doubts/uncounted|treasury/amount": 10000}),
            ("after-a-real-one", [first, count("early", 1, 10000, "cr", "treasury"), count("typed", 7, 10000, "cr", "treasury", before=10000, evidence=[])], rules, {
                **unsure, "counts/cr|treasury/state": "stale", "counts/cr|treasury/counted": 10000, "counts/cr|treasury/ageMs": 6 * DAY, "counts/cr|treasury/entries/0": "early",
                "doubts/stale-count|treasury/amount": 10000})]


@case
def first_entry():
    first = lambda **more: entry("open", "open", 0, [*cash(10000), *ship(1, 50000), mv(30000, "cr", "liability:borrowed lot=loan-1 party=vega", "equity:opening")], **more)
    purse, fleet = count("count-cash", 7, 10000, "cr", "treasury"), count("list-1", 7, 1, "item:hauler", "aurora", lot="ship-1")
    rules = policy(7 * DAY, places=PLACES, parties=PARTIES)
    solvent = lambda low: {"verdicts/solvent/value": 30000, "verdicts/solvent/low": low, "verdicts/solvent/high": 30000}
    return [("shown", [first(), purse, fleet], rules, {**solvent(30000), "doubts/no-evidence": None}),
            ("not-shown", [first(evidence=[]), purse, fleet], rules, {**solvent(10000 - 30000), "doubts/no-evidence/amount": 50000, "doubts/no-evidence/shifts/solvent/low": -50000,
                                                                      "doubts/no-evidence/shifts/pays-debts": None}),
            ("not-counted", [first(evidence=[]), fleet], rules, {**solvent(-30000), "doubts/no-evidence/shifts/solvent/low": -60000, "doubts/no-evidence/shifts/pays-debts/low": -10000,
                                                                 "doubts/uncounted|treasury/shifts/solvent/low": -10000, "verdicts/pays-debts/low": -30000})]


@case
def typed_away():
    purse, owed = "asset:cash place=treasury", "liability:payable lot=bill-1 party=vega"
    sale = entry("sale", "earn", DAY, [mv(2000, "cr", "revenue:service", purse)], purpose="shop", party="vega")
    bill = entry("bill", "spend", 2 * DAY, [mv(5000, "cr", owed, "expense:upkeep")], purpose="shop")
    less = lambda amount, evidence: entry("again", "spend", 2 * DAY, [mv(amount, "cr", "expense:upkeep", owed)], known=5 * DAY, corrects="bill", revision=2, evidence=evidence, purpose="shop")
    said = entry("sale", "earn", DAY, [mv(2000, "cr", "revenue:service", purse, "asserted")], purpose="shop", party="vega")
    lower = entry("sale-again", "earn", DAY, [mv(500, "cr", purse, "revenue:service", "asserted")], known=5 * DAY, corrects="sale", revision=2, evidence=[], purpose="shop", party="vega")
    rules = policy(7 * DAY, places=PLACES, parties=PARTIES, purposes=[purpose("shop", aim="earn")])
    books = lambda *more, cash_left=102000: [entry("open", "open", 0, cash(100000)), *more, count("count-cash", 7, cash_left, "cr", "treasury")]
    ends = lambda low, value, high: {f"verdicts/{name}/{end}": amount for name in ("earned", "pays:purpose:shop") for end, amount in (("low", low), ("value", value), ("high", high))}
    owes = lambda low, value: {"verdicts/solvent/low": low, "verdicts/solvent/value": value, "verdicts/pays-debts/low": low}
    doubt = lambda kind, low, high, count: {f"doubts/{kind}|-|-|shop/shifts/earned/low": low, f"doubts/{kind}|-|-|shop/shifts/earned/high": high, f"doubts/{kind}|-|-|shop/count": count}
    return [("bill", books(sale, bill), rules, {**ends(-3000, -3000, -3000), **owes(97000, 97000), "doubts/no-evidence": None}),
            ("with-a-note", books(sale, bill, less(5000, ["note-1"])), rules, {**ends(2000, 2000, 2000), **owes(102000, 102000), "doubts/no-evidence": None}),
            ("lower-on-the-same-receipt", books(sale, bill, less(4500, ["proof-bill"])), rules, {**ends(1500, 1500, 1500), **owes(101500, 101500), "doubts/no-evidence": None}),
            ("without-a-record", books(sale, bill, less(5000, [])), rules, {**ends(-3000, 2000, 2000), **owes(97000, 102000), **doubt("no-evidence", -5000, 0, 1), "doubts/no-evidence|-|-|shop/amount": 5000,
                                                                          "doubts/no-evidence|-|-|shop/turns/0": "earned"}),
            ("on-the-old-receipt", books(sale, bill, less(5000, ["proof-bill"])), rules, {**ends(-3000, 2000, 2000), **owes(97000, 102000), **doubt("no-evidence", -5000, 0, 1)}),
            ("lower-without-a-record", books(sale, bill, less(4500, [])), rules, {**ends(-3000, 1500, 1500), **owes(97000, 101500), **doubt("no-evidence", -4500, 0, 1)}),
            ("word-of-mouth", books(said, lower, cash_left=101500), rules, {**ends(0, 1500, 2000), **doubt("asserted", -1500, 500, 2)})]


@case
def late_purse():
    first = entry("open", "open", 0, [*cash(10000), mv(30000, "cr", "liability:borrowed lot=loan-1 party=vega", "equity:opening")])
    purse = lambda at, seen, **more: entry("purse", "open", at, cash(50000, "purse"), seen=seen, **more)
    look = lambda day, before=0: count(f"purse-{day}", day, 50000, "cr", "purse", before)
    till = count("count-cash", 7, 10000, "cr", "treasury")
    places = [*PLACES, {"id": "purse", "parent": None, "kind": "pilot"}]
    rules = policy(7 * DAY, places=places, parties=PARTIES)
    solvent = lambda low, value=30000: {"verdicts/solvent/low": low, "verdicts/solvent/value": value, "verdicts/solvent/high": value, "verdicts/pays-debts/low": low}
    found = {**solvent(10000 - 30000), "doubts/late-opening|purse/amount": 50000, "doubts/late-opening|purse/shifts/solvent/low": -50000, "doubts/late-opening|purse/shifts/earned/high": 50000,
             "verdicts/earned/value": 0, "verdicts/earned/low": 0, "verdicts/earned/high": 50000, "doubts/late-opening|purse/lines/0/line": "cash", "doubts/late-opening|purse/lines/0/amount": 50000}
    early = entry("purse-first", "count", DAY // 2, [mv(1, "count", "memo:contra", "memo:counted"), mv(50000, "cr", "memo:contra", "memo:counted")], place="purse")
    sure = {**solvent(30000), "doubts/late-opening": None}
    week = policy(14 * DAY, start=7 * DAY, places=places, parties=PARTIES)
    later = [count("count-cash", 14, 10000, "cr", "treasury"), count("purse-14", 14, 50000, "cr", "purse")]
    return [("opened-on-day-3", [first, purse(3 * DAY, 3 * DAY), look(3), look(7, 50000), till], rules, found),
            ("seen-on-day-3", [first, purse(0, 3 * DAY), look(3), look(7, 50000), till], rules, found),
            ("seen-in-time", [first, purse(0, DAY // 2), look(7), till], rules, sure),
            ("counted-in-time", [first, purse(0, 3 * DAY), early, look(7, 50000), till], rules, sure),
            ("without-a-record", [first, purse(0, 3 * DAY, evidence=[]), look(3), look(7, 50000), till], rules, {**found, "doubts/no-evidence": None}),
            ("not-even-counted", [first, purse(0, 3 * DAY, evidence=[]), till], rules, {**solvent(10000 - 30000), "doubts/late-opening": None, "doubts/no-evidence/shifts/solvent/low": -50000,
                                                                                        "doubts/uncounted|purse/shifts/solvent/low": -50000}),
            ("a-week-later", [first, purse(0, 3 * DAY), *later], week, {**solvent(10000 - 30000), "doubts/late-opening|purse/shifts/earned": None, "verdicts/earned/firm": True})]


@case
def dear_stranger():
    purse = "asset:cash place=treasury"
    bought = lambda party: [entry("open", "open", 0, cash(60000)),
                            entry("buy", "buy", DAY, [mv(50000, "cr", purse, "asset:plant item=hauler"), mv(1, "item:hauler", "in:bought", "held:service")], place="aurora", lot="ship-1", party=party),
                            count("count-cash", 7, 10000, "cr", "treasury"), count("list-1", 7, 1, "item:hauler", "aurora", lot="ship-1")]
    asked, rules = [quote("hauler", "aurora", "ask", 9000, 1, 1)], lambda quotes: policy(7 * DAY, places=PLACES, parties=[*PARTIES, {"id": "pilot-5", "kind": "related"}], quotes=quotes)
    row, doubt = "dear/{}|plant|hauler|-|ship-1", "doubts/{}|-|-|-|{}/amount"
    solvent = lambda low: {"verdicts/solvent/value": 60000, "verdicts/solvent/low": low, "verdicts/solvent/high": 60000}
    return [("asked-for-less", bought("stranger-1"), rules(asked), {
                **solvent(60000 - 41000), row.format("stranger-1") + "/kind": "unknown", row.format("stranger-1") + "/above": 50000 - 9000, row.format("stranger-1") + "/open": 41000,
                doubt.format("unknown-party", "stranger-1"): 41000}),
            ("nobody-asks", bought("stranger-1"), rules([]), {**solvent(60000), row.format("stranger-1"): None}),
            ("from-a-friend", bought("pilot-5"), rules([]), {**solvent(60000 - 50000), row.format("pilot-5") + "/kind": "related", row.format("pilot-5") + "/open": 50000,
                                                             doubt.format("dear-from-friend", "pilot-5"): 50000})]


@case
def does_it_pay():
    purse, crates, water = "asset:cash place=treasury", "asset:stock item=crate", "asset:stock item=water"
    comes = lambda key, day, source, amount, who="shop", **more: entry(key, "receive", day * DAY, [mv(amount, "cr", source, purse)], place="aurora", party="vega", purpose=who, **more)
    goes = lambda key, day, target, amount, who="shop", **more: entry(key, "pay", day * DAY, [mv(amount, "cr", purse, target)], place="aurora", party="kestrel", purpose=who, **more)
    buy = lambda item, units, cost, who, day=1: entry("buy", "buy", day * DAY, [mv(cost, "cr", purse, f"asset:stock item={item}"), mv(units, f"item:{item}", "in:bought", "held:free")], place="aurora", party="kestrel", purpose=who)
    sell = lambda item, units, price, cost, who, day=2: entry("sell", "sell", day * DAY, [
        mv(price, "cr", f"revenue:goods item={item}", purse), mv(cost, "cr", f"asset:stock item={item}", f"expense:goods item={item}", "allocated"), mv(units, f"item:{item}", "held:free", "out:sold")],
        place="aurora", party="vega", purpose=who)
    start, support, guest = entry("open", "open", 0, cash(100000)), comes("patron", 1, "revenue:support", 3900), lambda **more: comes("guest", 3, "revenue:service", 100, **more)
    rent, fuel = lambda **more: goes("rent", 2, "expense:upkeep", 3000, **more), lambda day=3: goes("fuel", day, "expense:fuel", 2500, "order-1")
    seen = lambda left, day=7, **shelf: [count("count-cash", day, left, "cr", "treasury"), *(count(f"count-{item}", day, units, f"item:{item}", "aurora") for item, units in shelf.items())]
    names = [purpose("shop", aim="earn"), purpose("supply", aim="earn"), purpose("order-1", level="order", aim="earn")]
    rules = lambda day=7, first=0: policy(day * DAY, start=first * DAY, places=PLACES, parties=PARTIES, purposes=names, quotes=[quote("crate", "aurora", "bid", 500, 20, day)])

    def says(who, word, value, firm=True, low=None, high=None, **case):
        row = f"verdicts/pays:purpose:{who}"
        return {f"{row}/answer": word, f"{row}/value": value, f"{row}/firm": firm, f"{row}/low": value if low is None else low, f"{row}/high": value if high is None else high,
                **{f"purposes/{who}/case/{key}": told for key, told in case.items()}}

    kept = {"runs": True, "endsMs": 31 * DAY, "sales": 3000, "goodsSales": 3000, "goodsCost": 2000, "cost": 4500, "worked": False, "feeds": False}
    month = [buy("crate", 12, 6000, "order-1"), sell("crate", 4, 3000, 2000, "order-1", 31), fuel(32)]
    lost = "doubts/no-evidence|-|-|shop/shifts/pays:purpose:shop"
    return [("patron-alone", [start, support, *seen(103900)], rules(), says("shop", "quiet", 3900, happened=True, runs=False, endsMs=None, feeds=False, worked=False, cost=0, sales=0, holds=0, fromFriends=0)),
            ("patron-and-rent", [start, support, rent(), *seen(100900)], rules(), says("shop", "no", 900, cost=3000, sales=0)),
            ("patron-and-a-guest", [start, support, rent(), guest(), *seen(101000)], rules(), says("shop", "yes", 1000, cost=3000, sales=100, goodsSales=0)),
            ("guest-without-a-record", [start, support, rent(), guest(evidence=[]), *seen(101000)], rules(), {
                **says("shop", "yes", 1000, False, 900), f"{lost}/low": -100, f"{lost}/fewer": 100, f"{lost}/high": 0, f"{lost}/more": 0, f"{lost}/stuck": 0, f"{lost}/wakes": None}),
            ("rent-without-a-record", [start, support, rent(evidence=[]), *seen(100900)], rules(), {**says("shop", "no", 900, False, 900, 3900), f"{lost}/low": 0, f"{lost}/high": 3000}),
            ("order-that-holds-enough", [start, buy("crate", 12, 6000, "order-1"), sell("crate", 4, 3000, 2000, "order-1"), fuel(), *seen(94500, crate=8)], rules(), says("order-1", "unfinished", -1500, holds=4000, **kept)),
            ("order-that-holds-too-little", [start, buy("crate", 8, 4000, "order-1"), sell("crate", 4, 3000, 2000, "order-1"), fuel(), *seen(96500, crate=4)], rules(), says("order-1", "no", -1500, holds=2000, **kept)),
            ("order-with-nothing-sold", [start, buy("crate", 8, 4000, "order-1"), fuel(), *seen(93500, crate=8)], rules(), says("order-1", "unfinished", -2500, holds=4000, cost=2500, sales=0, runs=True)),
            ("order-after-its-month", [start, *month, *seen(94500, 37, crate=8)], rules(37, 30), says("order-1", "no", -1500, holds=4000, **{**kept, "runs": False})),
            ("supply-for-the-shop", [start, buy("water", 10, 4000, "supply"), sell("water", 10, 6000, 4000, "shop"), *seen(102000, water=0)], rules(), {
                **says("supply", "feeds", 0, happened=True, feeds=True, cost=0, sales=0, holds=0), **says("shop", "yes", 2000, cost=4000, sales=6000, goodsSales=6000, goodsCost=4000, feeds=False)})]


@case
def whose_loss():
    purse, crates = "asset:cash place=treasury", "item=crate place=aurora"
    buy = lambda key, cost, order, units=10, hour=24: entry(key, "buy", hour * DAY // 24, [mv(cost, "cr", purse, f"asset:stock {crates}"), mv(units, "item:crate", "in:bought", "held:free")], place="aurora", party="vega", purpose=order)
    took = lambda units, cost: entry("raid", "lose", 2 * DAY, [mv(cost, "cr", f"asset:stock {crates}", "expense:loss item=crate", "allocated"), mv(units, "item:crate", "held:free", "out:lost")], place="aurora")
    both = lambda one, two: {f"purposes/{order}/{key}": -amount for order, amount in (("order-1", one), ("order-2", two)) for key in ("net", "inherited")}

    def sell(key, price, cost, written=0, units=10, order="order-1", till=purse):
        moves = [mv(price, "cr", "revenue:goods item=crate", till), mv(cost, "cr", f"asset:stock {crates}", "expense:goods item=crate", "allocated")]
        moves += [mv(written, "cr", f"asset:stock {crates}", f"asset:writedown {crates}", "allocated")] if written else []
        return entry(key, "sell", 3 * DAY, [*moves, mv(units, "item:crate", "held:free", "out:sold")], place="aurora", party="vega", purpose=order)

    off = lambda amount, **more: entry("off", "impair", 2 * DAY, [mv(amount, "cr", f"asset:writedown {crates}", "expense:impairment item=crate", "estimated")], place="aurora", **more)
    raid = entry("raid", "lose", 2 * DAY, [mv(5000, "cr", f"asset:stock {crates}", "expense:loss item=crate", "allocated"), mv(5, "item:crate", "held:free", "out:lost")], place="aurora")
    less = entry("raid-again", "lose", 2 * DAY, [mv(3000, "cr", "expense:loss item=crate", f"asset:stock {crates}", "allocated"), mv(3, "item:crate", "out:lost", "held:free")], known=3 * DAY, corrects="raid", revision=2, place="aurora")
    gone = entry("gone", "count", 2 * DAY, [mv(5000, "cr", f"asset:stock {crates}", f"equity:unidentified {crates}", "unexplained"), mv(5, "item:crate", "held:free", "out:missing")], place="aurora")
    claim = "lot=claim-1 party=vega"
    unpaid = entry("off", "impair", 3 * DAY, [mv(15000, "cr", f"asset:allowance {claim}", f"expense:credit {claim}", "estimated")])
    insured = entry("insured", "collect", 4 * DAY, [mv(3000, "cr", "revenue:recovery item=crate", purse)], place="aurora", party="vega")
    rules = policy(7 * DAY, places=PLACES, parties=PARTIES, purposes=[purpose("order-1", level="order", aim="earn"), purpose("order-2", level="order", aim="earn"), purpose("watch")],
                   quotes=[quote("crate", "aurora", "bid", 400, 5, 7)])
    first, rest, start = buy("buy-1", 10000, "order-1"), sell("sale", 6000, 5000, units=5), entry("open", "open", 0, cash(100000))
    books = lambda cash_left, *more: [start, *more, count("count-cash", 7, cash_left, "cr", "treasury")]
    ends = lambda low, value, high, order="order-1": {f"verdicts/pays:purpose:{order}/{end}": amount for end, amount in (("low", low), ("value", value), ("high", high))}
    share = lambda low, kind: {f"doubts/{kind}|aurora|crate/shifts/pays:purpose:order-1/low": low}
    return [("written-off", books(95000, first, off(6000), sell("sale", 5000, 4000, 6000)), rules, {
                **ends(-5000, -5000, -5000), "purposes/order-1/net": -5000, "purposes/order-1/cost": 10000, "purposes/order-1/direct": -5000, "purposes/order-1/inherited": -6000, "purposes/order-1/elsewhere": 0,
                "purposes/order-1/lines/2/line": "impairment", "purposes/order-1/lines/2/amount": -6000, "purposes/order-1/toDate/net": -5000, "purposes/-/inherited": 6000, "purposes/-/net": 0, "verdicts/earned/value": -5000,
                "verdicts/pays:purpose:order-1/firm": True}),
            ("claim-written-off", books(90000, first, sell("sale", 15000, 10000, till=f"asset:receivable {claim}"), unpaid), rules, {
                **ends(-10000, -10000, -10000), "purposes/order-1/inherited": -15000, "purposes/order-1/lines/2/line": "uncollectible", "purposes/order-1/lines/2/amount": -15000}),
            ("raided", books(96000, first, raid, rest), rules, {**ends(-4000, -4000, -4000), "purposes/order-1/inherited": -5000, "purposes/order-1/lines/2/line": "casualties", "purposes/order-1/lines/2/amount": -5000}),
            ("raided-and-insured", books(99000, first, raid, rest, insured), rules, {
                **ends(-1000, -1000, -1000), "purposes/order-1/inherited": -2000, "purposes/order-1/revenue": 9000, "purposes/order-1/lines/1/line": "recoveries", "purposes/order-1/lines/1/amount": 3000, "purposes/-/inherited": 2000}),
            ("raid-corrected", books(99600, first, raid, less, sell("sale", 9600, 8000, units=8)), rules, {**ends(-400, -400, -400), "purposes/order-1/inherited": -2000, "purposes/-/inherited": 2000}),
            ("missing", books(96000, first, gone, rest), rules, {**ends(-4000, 1000, 1000), **share(-5000, "missing-goods"), "verdicts/pays:purpose:order-1/firm": False, "purposes/order-1/inherited": 0}),
            ("two-orders", books(100000, first, buy("buy-2", 6000, "order-2"), off(4000), sell("sale-1", 8000, 6000, 2000), sell("sale-2", 8000, 6000, 2000, order="order-2")), rules, {
                **ends(-500, -500, -500), **ends(500, 500, 500, "order-2"), "purposes/order-1/inherited": -2500, "purposes/order-2/inherited": -1500, "purposes/-/inherited": 4000}),
            ("two-buyers", books(86500, buy("buy-2", 7500, "order-2", 15, 1), buy("buy-1", 6000, "order-1", 20, 2), took(19, 7329)), rules, both(3257, 7329 - 3257)),
            ("half-a-hundredth", books(99970, buy("buy-2", 15, "order-2", hour=1), buy("buy-1", 15, "order-1", hour=2), took(2, 3)), rules, both(2, 1)),
            ("under-the-watch", books(95000, first, off(6000, purpose="watch"), sell("sale", 5000, 4000, 6000)), rules, {
                **ends(-5000, 1000, 1000), "verdicts/pays:purpose:order-1/elsewhere": 6000, "verdicts/pays:purpose:order-1/friendly": 0, "verdicts/pays:purpose:order-1/firm": False,
                "purposes/order-1/inherited": 0, "purposes/order-1/elsewhere": 6000, "purposes/order-1/toDate/elsewhere": 6000, "purposes/watch/net": -6000}),
            ("never-counted", books(96000, first, rest), rules, {**ends(1000 - 5000, 1000, 1000), **share(-5000, "uncounted"), "doubts/uncounted|aurora|crate/shifts/pays:purpose:order-1/stuck": 5000,
                "verdicts/pays:purpose:order-1/firm": False, "verdicts/earned/low": 1000 - 5000}),
            ("not-written-off", [*books(96000, first, rest), count("count-crates", 7, 5, "item:crate", "aurora")], rules, {
                **ends(1000 - 3000, 1000, 1000), **share(-3000, "impairment-indicated"), "verdicts/pays:purpose:order-1/firm": False, "doubts/impairment-indicated|aurora|crate/amount": 5000 - 5 * 400})]


@case
def forgotten_purpose():
    purse, homes = "asset:cash place=treasury", [*PLACES, *({"id": key, "parent": up, "kind": kind} for key, up, kind in
                                                          (("pilot-1", None, "pilot"), ("ship-1", "pilot-1", "ship"), ("pilot-2", None, "pilot"), ("ship-2", "pilot-2", "ship")))]
    sale = lambda key, at, item, units, price, cost, **who: entry(key, "sell", at, [
        mv(price, "cr", f"revenue:goods item={item}", purse), mv(cost, "cr", f"asset:stock item={item}", f"expense:goods item={item}", "allocated"), mv(units, f"item:{item}", "held:free", "out:sold")],
        place="aurora", party="vega", **who)
    shop, water = {"actor": "pilot-1", "purpose": "shop"}, sale("sale", DAY, "water", 4, 6000, 4000, actor="pilot-1", purpose="shop")
    burn = lambda tank="aurora", cost=2500, at=2 * DAY, **who: entry("fuel", "use", at, [
        mv(cost, "cr", f"asset:stock item=fuel place={tank}", "expense:fuel item=fuel", "allocated"), mv(25, "item:fuel", f"held:free place={tank}", "out:used")], place="aurora", **who)
    begin = lambda *more: entry("open", "open", 0, cash(100000) + stock("water", 4, 4000, "aurora") + [part for place in more for part in stock("fuel", 25, 2500, place)])
    rules = lambda **more: policy(7 * DAY, **{"places": homes, "parties": PARTIES, "purposes": [purpose("shop", aim="earn", goals=[("guests", 4)])], **more})
    till = lambda amount, day=7: count("count-cash", day, amount, "cr", "treasury")
    ends = lambda low, value, high: {f"verdicts/pays:purpose:shop/{end}": amount for end, amount in (("low", low), ("value", value), ("high", high))}
    row = "doubts/no-purpose|-|-|shop"
    found = {**ends(-500, 2000, 2000), "verdicts/pays:purpose:shop/firm": False, f"{row}/amount": 2500, f"{row}/shifts/pays:purpose:shop/low": -2500, f"{row}/shifts/pays:purpose:shop/high": 0, f"{row}/count": 1,
             f"{row}/turns/0": "pays:purpose:shop", "verdicts/earned/value": -500, "verdicts/earned/low": -500, "purposes/-/net": -2500, "purposes/shop/inherited": 0}
    sure = {**ends(2000, 2000, 2000), "verdicts/pays:purpose:shop/firm": True, "doubts/no-purpose": None}
    fetched = entry("fetch", "buy", DAY // 24, [mv(2500, "cr", purse, "asset:stock item=fuel"), mv(25, "item:fuel", "in:bought", "held:free")], place="aurora", party="vega", actor="pilot-2", purpose="shop")
    scrap = sale("scrap", 3 * DAY, "scrap", 2, 3000, 0, actor="pilot-1")
    scrap["moves"] = [m for m in scrap["moves"] if m["amount"] != "0"]
    heap = entry("heap", "open", 0, [mv(2, "item:scrap", "in:opening place=aurora", "held:free place=aurora")])
    lost = entry("short", "count", 4 * DAY, [mv(1500, "cr", "asset:cash place=pilot-1", "equity:unidentified place=pilot-1", "unexplained")], place="pilot-1")
    pocket = [entry("pocket", "open", 0, cash(4000, "pilot-1"), evidence=["proof-open"]), count("count-pocket", 7, 2500, "cr", "pilot-1")]
    guest = lambda key, amount, **who: entry(key, "serve", 5 * DAY, [mv(amount, "metric:guests", "outcome:measured", "outcome:achieved")], place="aurora", **who)
    order = lambda at: [begin("aurora"), burn(at=at, actor="pilot-1"), entry("start", "log", 2 * DAY, [mv(3600000, "ms", "time:available", "time:work")], actor="pilot-1", purpose="shop"),
                        sale("sale", 8 * DAY, "water", 4, 6000, 4000, actor="pilot-1", purpose="shop"), till(106000, 14)]
    looks = lambda *moves: entry("look", "count", 3 * DAY, list(moves), place="aurora", actor="pilot-1")
    crates, asked = {"actor": "pilot-1", "purpose": "order-1"}, lambda at: [{"revision": 1, "effectiveMs": str(at), "admittedMs": str(at), "status": "active", "officer": "steward", "authority": "vote-1", "ceiling": None}]
    fetch = entry("crates", "buy", 3 * DAY, [mv(4000, "cr", purse, "asset:stock item=crate"), mv(10, "item:crate", "in:bought", "held:free")], place="aurora", party="vega", **crates)
    way = [begin("aurora"), burn(actor="pilot-1"), fetch, sale("sale", 4 * DAY, "crate", 10, 6000, 4000, **crates), till(102000)]
    trip = lambda at: rules(purposes=[purpose("order-1", level="order", aim="earn", revisions=asked(at))])
    goal = lambda low: {f"verdicts/pays:purpose:order-1/{end}": amount for end, amount in (("low", low), ("value", 2000), ("high", 2000))}
    since = rules(purposes=[purpose("shop", level="order", aim="earn")], period={"fromMs": str(7 * DAY), "toMs": str(14 * DAY), "knownByMs": str(14 * DAY)})
    wanted = [quote("scrap", "aurora", "ask", 100, 2, 7)]
    return [("by-the-shops-pilot", [begin("aurora"), water, burn(actor="pilot-1"), till(106000)], rules(), found),
            ("by-another-pilot", [begin("aurora"), water, burn(actor="pilot-2"), till(106000)], rules(), sure),
            ("with-its-purpose", [begin("aurora"), water, burn(**shop), till(106000)], rules(), {**ends(-500, -500, -500), "doubts/no-purpose": None}),
            ("bought-by-the-shop", [begin(), fetched, water, burn(actor="pilot-2"), till(103500)], rules(), found),
            ("from-the-pilots-ship", [begin("ship-1"), water, burn("ship-1"), till(106000)], rules(), found),
            ("from-another-ship", [begin("ship-2"), water, burn("ship-2"), till(106000)], rules(), sure),
            ("fuel-and-a-sale", [begin("aurora"), heap, water, burn(actor="pilot-1"), scrap, till(109000)], rules(quotes=wanted), {**ends(-500, 2000, 5000), f"{row}/amount": 5500, f"{row}/count": 2, f"{row}/inputs/scrap/units": 2}),
            ("short-in-the-pocket", [begin(), *pocket, water, lost, till(106000)], rules(), {**ends(500, 2000, 2000), "doubts/unidentified-payment|pilot-1/shifts/pays:purpose:shop/low": -1500, "doubts/no-purpose": None}),
            ("a-guest-nobody-wrote-down", [begin(), water, guest("guests-1", 3, **shop), guest("guest-4", 1, actor="pilot-1"), till(106000)], rules(), {
                "verdicts/reached:shop:guests/value": 3, "verdicts/reached:shop:guests/low": 3, "verdicts/reached:shop:guests/high": 4, "verdicts/reached:shop:guests/firm": False,
                f"{row}/unit": "metric:guests", f"{row}/amount": 1}),
            ("counted-by-the-shops-pilot", [begin("aurora"), water, looks(mv(2500, "cr", "asset:stock item=fuel", "equity:unidentified item=fuel", "unexplained"), mv(25, "item:fuel", "held:free", "out:missing")), till(106000)], rules(), sure),
            ("written-down-by-the-shops-pilot", [begin("aurora"), water, looks(mv(2500, "cr", "asset:writedown item=fuel", "expense:impairment item=fuel", "estimated")), till(106000)], rules(), {**sure, "purposes/-/net": -2500}),
            ("found-by-the-shops-pilot", [begin("aurora"), water, looks(mv(3100, "cr", "equity:unidentified place=treasury", "asset:cash place=treasury", "unexplained")), till(109100)], rules(), sure),
            ("before-the-order", order(DAY), since, sure),
            ("after-its-first-entry", order(3 * DAY), since, {**ends(-500, 2000, 2000), "verdicts/pays:purpose:shop/span": "start", "verdicts/earned/value": 2000}),
            ("on-the-way-out", way, trip(DAY), {**goal(-500), "verdicts/pays:purpose:order-1/firm": False, "doubts/no-purpose|-|-|order-1/shifts/pays:purpose:order-1/low": -2500}),
            ("approved-after-the-way-out", way, trip(3 * DAY), {**goal(2000), "verdicts/pays:purpose:order-1/firm": True, "doubts/no-purpose": None})]


@case
def lost_without_a_price():
    purse, shop = "asset:cash place=treasury", {"purpose": "shop"}
    units = lambda amount, source, target: [mv(amount, f"{word}:water", source, target) for word in ("item", "unpriced")]
    dug = entry("dug", "mine", DAY, units(10, "in:mined", "held:free"), place="aurora", **shop)
    start = [entry("open", "open", 0, cash(100000)), entry("guests", "serve", DAY, [mv(2000, "cr", "revenue:service", purse)], place="aurora", party="guests", **shop), dug]
    goes = lambda key, kind, day, way, amount=5, source="held:free", **who: entry(key, kind, day * DAY, units(amount, source, way), place="aurora", **who)
    short, raid = goes("short", "count", 3, "out:missing"), goes("raid", "lose", 3, "out:lost")
    sold = entry("sold", "sell", 3 * DAY, [mv(5000, "cr", "revenue:goods item=water", purse), *units(10, "held:free", "out:sold")], place="aurora", party="vega")
    crates = entry("bought", "buy", DAY, [mv(4000, "cr", purse, "asset:stock item=water"), mv(10, "item:water", "in:bought", "held:free")], place="aurora", party="vega", purpose="order-1")
    half = entry("short", "count", 3 * DAY, [mv(2000, "cr", "asset:stock item=water", "equity:unidentified item=water", "unexplained"), mv(10, "item:water", "held:free", "out:missing"), mv(5, "unpriced:water", "held:free", "out:missing")], place="aurora")
    seen = lambda left, cash_left=102000: [count("count-cash", 7, cash_left, "cr", "treasury"), count("count-water", 7, left, "item:water", "aurora")]
    one, two = [quote("water", "aurora", "ask", 600, 50, 7)], [quote("water", "aurora", "ask", 600, 5, 7), quote("water", "aurora", "ask", 800, 10, 7)]
    rules = lambda quotes=one: policy(7 * DAY, places=PLACES, parties=PARTIES, purposes=[purpose("shop", aim="earn"), purpose("order-1", level="order", aim="earn")], quotes=quotes)
    ends = lambda who, low, value, high: {f"verdicts/{who}/{end}": amount for end, amount in (("low", low), ("value", value), ("high", high))}
    both = lambda low, value=2000, high=2000: {**ends("earned", low, value, value), **ends("pays:purpose:shop", low, 2000, high)}
    row = "doubts/unpriced-cost|aurora|water"
    says = lambda line, amount, count: {f"{row}/amount": count, f"{row}/inputs/water/units": count, f"{row}/lines/0/line": line, f"{row}/lines/0/amount": amount, f"{row}/shifts/pays:purpose:shop/low": -amount, "verdicts/solvent/low": 102000}
    return [("missing", [*start, short, *seen(5)], rules(), {**both(-1000), **says("unidentified", 3000, 5)}),
            ("raided", [*start, raid, *seen(5)], rules(), {**both(-1000), **says("casualties", 3000, 5)}),
            ("missing-and-given-up", [*start, short, goes("given-up", "lose", 5, "out:lost", source="out:missing"), *seen(5)], rules(), {**both(-1000), **says("casualties", 3000, 5), f"{row}/count": 2}),
            ("missing-and-found", [*start, short, goes("found", "classify", 5, "held:free", source="out:missing"), *seen(10)], rules(), {**both(2000), "doubts/unpriced-cost": None}),
            ("nobody-asks", [*start, short, *seen(5)], rules([]), {**both(None), f"{row}/worth": None, f"{row}/lines/0/amount": None}),
            ("never-counted", [*start, seen(0)[0]], rules(), {**both(-4000), "doubts/uncounted|aurora|water/amount": 10, "doubts/uncounted|aurora|water/inputs/water/units": 10, "doubts/uncounted|aurora|water/lines/0/line": "unidentified",
                "doubts/uncounted|aurora|water/lines/0/amount": 6000, "doubts/uncounted|aurora|water/shifts/pays:purpose:shop/low": -6000}),
            ("sold-for-nobody", [*start, sold, *seen(0, 107000)], rules(), {
                **ends("earned", 1000, 7000, 7000), **ends("pays:purpose:shop", 1000, 2000, 7000), f"{row}/lines/0/line": "cost-of-sales", f"{row}/lines/0/amount": 6000, f"{row}/shifts/pays:purpose:shop": None,
                "doubts/no-purpose|-|-|shop/amount": 5000, "doubts/no-purpose|-|-|shop/inputs/water/units": 10, "doubts/no-purpose|-|-|shop/shifts/pays:purpose:shop/low": -1000, "doubts/no-purpose|-|-|shop/shifts/pays:purpose:shop/high": 5000,
                "doubts/no-purpose|-|-|shop/shifts/pays:purpose:shop/more": 5000}),
            ("lost-by-an-order", [*start, goes("raid", "lose", 3, "out:lost", purpose="order-1"), *seen(5)], rules(), {
                **both(-1000), **ends("pays:purpose:order-1", -3000, 0, 0), "doubts/unpriced-cost|aurora|water|order-1/shifts/pays:purpose:order-1/low": -3000, "doubts/unpriced-cost|aurora|water|order-1/shifts/pays:purpose:shop/low": -3000}),
            ("two-suppliers", [*start, crates, half, *seen(10, 98000)], rules(), {
                **both(-1000), **ends("earned", -3000, 2000, 2000), **ends("pays:purpose:order-1", -2000, 0, 0), f"{row}/amount": 5, f"{row}/shifts/pays:purpose:order-1": None, "doubts/missing-goods|aurora|water/shifts/pays:purpose:shop": None}),
            ("two-asks", [*start, short, goes("used", "use", 5, "out:used", **shop), *seen(0)], rules(two), {
                **both(-5000), f"{row}|-/shifts/pays:purpose:shop/low": -3000, f"{row}|shop/shifts/pays:purpose:shop/low": -4000, f"{row}|-/shifts/earned/low": -3000, f"{row}|shop/shifts/earned/low": -4000})]


def files():
    out = {}
    for name, make in CASES.items():
        for part, books, rules, expect in make():
            stem = f"{name}/{part}." if part else f"{name}/"
            values = {k: v if v is None or isinstance(v, (bool, str)) else str(v) for k, v in expect.items()}
            if rules is None:
                out[f"{stem}expect.json"] = page({"from": books[0], "to": books[1], "values": values})
                continue
            text = lines(books)
            shared = next((path for path, kept in out.items() if path.startswith(f"{name}/") and kept == text), None)
            if shared is None:
                shared = f"{stem}journal.ndjson"
                out[shared] = text
            out[f"{stem}policy.json"] = page(rules)
            out[f"{stem}expect.json"] = page({"journal": shared.split("/")[1], "values": values})
    return {**out, **booked.files()}


if __name__ == "__main__":
    written = {**files(), **(booked.journals(sys.argv[2]) if sys.argv[1:2] == ["--book"] else {})}
    for path, text in written.items():
        target = HERE / path
        target.parent.mkdir(exist_ok=True)
        target.write_text(text)
    print(json.dumps({"files": len(written), "cases": len(CASES) + len(booked.STORIES)}))
