"""Stories told as events. gaiap book turns them into journals: python3 examples/close/make.py --book gaiap"""

import pathlib
import subprocess
import sys
import tempfile

from notation import DAY, PURSE, begins, buys, earns, event, lines, looks, page, pays, policy, purpose, purse, raids, sells, thing, uses

STORIES = {}
HOUR = 3_600_000
SHOP, ORDER = purpose("shop", aim="earn"), purpose("order-1", level="order", aim="earn")
MINE = purpose("mine", aim="make", goals=[("water", 10)])
STATIONS = [{"id": name, "parent": None, "kind": kind} for name, kind in (("treasury", "account"), ("aurora", "station"), ("borealis", "station"), ("quarry", "station"))]
HOLD = {"id": "hold:pilot-1", "parent": None, "kind": "ship"}
KINDS = {"guests": "autonomous", "vega": "independent", "kestrel": "independent", "pilot-5": "related"}
UNSEEN = {"at": None}


def story(make):
    STORIES[make.__name__.replace("_", "-")] = make
    return make


def rules(*purposes, days=7, places=STATIONS, **more):
    return policy(days * DAY, known=(days + 1) * DAY, purposes=list(purposes), places=list(places), parties=[{"id": name, "kind": kind} for name, kind in KINDS.items()], **more)


def ends(name, low, value, high, **more):
    kept = {"low": low, "value": value, "high": high, **more}
    return {f"verdicts/{name if name in ('earned', 'solvent', 'pays-debts', 'without-friends') else f'pays:purpose:{name}'}/{key}": amount for key, amount in kept.items()}


def bid(item, price, depth, day, place="aurora", side="bid"):
    return {"item": item, "place": place, "side": side, "price": str(price), "depth": str(depth), "atMs": str(day * DAY)}


@story
def what_follows():
    first, sale = begins(100000, thing("plate", 10, 10000)), sells("sale", 2 * DAY, "plate", 10, 5000)
    cheap = lambda **more: buys("cheap", DAY, "plate", 90, 900, purpose="order-1", **more)
    seen, row = [purse(7 * DAY, 100000 - 900 + 5000), looks("shelf", 7 * DAY, "aurora", plate=90)], "doubts/asserted|-|-|order-1/shifts/pays:purpose:shop"
    cost, both = 10900 * 10 // 100, rules(SHOP, ORDER)
    late = buys("late", None, "plate", 10, 10000, purpose="mine", seen=6 * DAY)
    twice = [buys(name, DAY + minute * 60000, "plate", 10, 1000, purpose="order-1", evidence=["proof-of-one"]) for minute, name in enumerate(("cheap", "again"))]
    ask = bid("plate", 900, 50, 7, side="ask")
    job = event("job-begins", "begin", 2 * DAY, {"as": "job", "goods": [thing("water", 10)], "from": {"place": "aurora"}}, place="aurora", purpose="shop", lot="job-1")
    made = lambda proof: event("job-ends", "yield", 3 * DAY, {"used": [thing("water", 10)], "goods": [thing("plate", 10)], "final": True, "to": {"place": "aurora"}}, evidence=proof, purpose="shop", lot="job-1")
    input_of = [begins(100000), buys("water", DAY, "water", 10, 3000), job]
    output_of = [earns("guests", 4 * DAY, 2000), sells("sale", 5 * DAY, "plate", 10, 5000), purse(7 * DAY, 104000), looks("shelf", 7 * DAY, "aurora", water=0, plate=0)]
    shared = [begins(100000), buys("ours", DAY, "plate", 30, 30000), buys("theirs", 2 * DAY, "plate", 30, 30000, purpose="order-1", evidence=[]), raids("raid", 3 * DAY, "plate", 30),
              earns("guests", 5 * DAY, 20000), purse(7 * DAY, 60000), looks("shelf", 7 * DAY, "aurora", plate=30)]
    left = [begins(100000, thing("plate", 30, 30000)), buys("bought", DAY, "plate", 30, 30000, party="vega", evidence=[]), sells("back", 2 * DAY, "plate", 20, 20000), raids("raid", 3 * DAY, "plate", 10),
            earns("guests", 5 * DAY, 10000), purse(7 * DAY, 100000), looks("shelf", 7 * DAY, "aurora", plate=30)]
    bare = [begins(100000), buys("typed", DAY, "plate", 10, 1000, purpose="order-1", evidence=[]), sells("to-a-friend", 2 * DAY, "plate", 10, 6000, party="pilot-5", purpose="order-1"),
            buys("back", 3 * DAY, "plate", 10, 4000, party="pilot-5"), raids("raid", 4 * DAY, "plate", 1), purse(7 * DAY, 101000), looks("shelf", 7 * DAY, "aurora", plate=9)]
    return [
        ("with-a-record", [first, cheap(), sale, *seen], both, {
            "performance/cost-of-sales/amount": cost, **ends("shop", 5000 - cost, 5000 - cost, 5000 - cost, answer="yes", firm=True), "status": "closed"}),
        ("nobody-can-show-it", [first, cheap(evidence=[]), sale, *seen], both, {
            **ends("shop", 5000 - 10000, 5000 - cost, 5000 - cost, answer="yes", atLow="no", firm=False), f"{row}/low": cost - 10000, f"{row}/high": 0, "status": "provisional"}),
        ("booked-twice", [first, *twice, sale, purse(7 * DAY, 103000), looks("shelf", 7 * DAY, "aurora", plate=20)], both, {
            **ends("shop", 5000 - 11000 // 2, 5000 - 12000 // 3, 5000 - 12000 // 3, firm=False)}),
        ("nobody-noted-when", [begins(100000, thing("plate", 10, 1000)), late, sells("sale", 3 * DAY, "plate", 10, 5000), purse(7 * DAY, 105000), looks("shelf", 7 * DAY, "aurora", plate=0)], rules(SHOP, MINE), {
            **ends("shop", 5000 - 11000 // 2, 5000 - 1000, 5000 - 1000, firm=False), "doubts/no-clock|-|-|mine/shifts/pays:purpose:shop/low": 1000 - 11000 // 2}),
        ("whose-goods-were-lost", shared, both, {**ends("shop", 20000 - 30000, 20000 - 15000, 20000 - 15000, firm=False), **ends("order-1", -15000, -15000, 0)}),
        ("some-went-back-before", left, both, ends("shop", 10000 - 10000 * 10 // 40, 10000 - 10000 * 10 // 40, 10000, firm=True)),
        ("lost-after-it-came-back", bare, rules(SHOP, ORDER, quotes=[ask]), {**ends("order-1", 0 - 900, 0 - 100, 0), **ends("shop", 0, 6000 - 4000, 6000 - 4000)}),
        ("a-product", [*input_of, made(None), *output_of], rules(SHOP, quotes=[ask]), {**ends("shop", 4000, 2000 + 5000 - 3000, 4000, firm=True)}),
        ("a-product-that-nobody-saw", [*input_of, made([]), *output_of], rules(SHOP, quotes=[ask]), {**ends("shop", 2000 + 5000 - 10 * 900, 2000 + 5000 - 3000, 2000 + 5000, firm=False)})]


@story
def without_a_time():
    water = [begins(100000, thing("water", 90, 9000)), earns("guests", HOUR, 1000, party="vega"), uses("mine-drinks", 2 * DAY, "water", 80, "supplies", purpose="mine")]
    pair = [buys("dear", None, "water", 10, 11000, seen=6 * DAY), sells("sale", None, "water", 10, 4000, seen=6 * DAY)]
    plates = lambda **when: [begins(100000, thing("plate", 10, 10000)), buys("from-vega", item="plate", units=10, amount=21000, party="vega", **when), sells("to-vega", 12 * DAY, "plate", 10, 20000),
                             looks("shelf", 14 * DAY, "aurora", plate=10)]
    crates = lambda **when: [begins(100000, thing("crate", 10, 8000)), sells("to-a-friend", item="crate", units=10, amount=10000, party="pilot-5", **when)]
    bids = rules(SHOP, quotes=[bid("crate", 1200, 10, 1), bid("crate", 300, 10, 6)])
    since = {"revision": 1, "effectiveMs": "0", "admittedMs": "0", "status": "active", "officer": "pilot-1", "authority": "vote-1", "ceiling": "10000"}
    young = [begins(100000, thing("water", 5, 4000)), sells("three", None, "water", 3, 2700, seen=4 * DAY, purpose="order-1"),
             sells("one", 4 * DAY, "water", 1, 400, party="kestrel", purpose="order-1"), looks("shelf", 7 * DAY, "aurora", water=1)]
    pool = [begins(100000, thing("water", 10, 8000)), earns("guests", HOUR, 1000, party="vega"), buys("cheap", 2 * DAY, "water", 20, 4000, purpose="mine"),
            sells("sale", None, "water", 9, 6000, seen=3 * DAY), looks("shelf", 7 * DAY, "aurora", water=30)]
    limit, name = rules(SHOP, days=14), "verdicts/pays:purpose:shop"
    return [
        ("two-that-only-hurt-together", [*water, *pair, looks("shelf", 7 * DAY, "aurora", water=10)], rules(SHOP, MINE), {
            **ends("shop", 1000 + 4000 - 12000 // 2, 1000, 1000 + 4000 - 1000, answer="yes", atLow="no", firm=False), "doubts/no-clock|-|-|shop/shifts/pays:purpose:shop/low": 0,
            "doubts/no-clock|-|-|shop/shifts/pays:purpose:shop/high": 3000, f"{name}/together/low": -2000, f"{name}/together/high": 0}),
        ("the-pool-changes", pool, rules(SHOP, MINE), {**ends("shop", 1000 + 6000 - 9 * 800, 1000, 1000 + 6000 - 9 * 400, firm=False)}),
        ("bought-on-day-4", plates(at=4 * DAY), limit, {**ends("shop", 20000 - 31000 // 2, 20000 - 31000 // 2, 20000 - 31000 // 2, firm=True)}),
        ("bought-on-day-5", plates(at=5 * DAY), limit, {**ends("shop", 20000 - 21000, 20000 - 21000, 20000 - 21000, firm=True)}),
        ("a-limit-begins", plates(at=None, seen=11 * DAY), limit, {**ends("shop", 20000 - 21000, 20000 - 10000, 20000 - 10000, firm=False)}),
        ("sold-on-day-1", crates(at=DAY), bids, {**ends("shop", 10000 - 8000, 10000 - 8000, 10000 - 8000, firm=True)}),
        ("sold-on-day-6", crates(at=6 * DAY), bids, {**ends("shop", 3000 - 8000, 10000 - 8000, 10000 - 8000, firm=False)}),
        ("a-price-ends", crates(at=None, seen=7 * DAY), bids, {**ends("shop", -8000, 0, 10000 - 8000, firm=False)}),
        ("since-the-opening", young, rules({**ORDER, "revisions": [since]}), {**ends("order-1", 400 - 800, 400 - 800, 400 - 800 + 2700 - 2400, answer="no", firm=True)})]


@story
def to_and_fro():
    crates, shop = begins(100000, thing("crate", 40, 32000)), rules(SHOP)
    plates, name = begins(100000, thing("plate", 10, 10000)), "verdicts/pays:purpose:shop"
    away = lambda **more: sells("away", item="crate", units=10, amount=20000, party="kestrel", **more)
    left = lambda units, item="crate": looks("shelf", 7 * DAY, "aurora", **{item: units})
    owed = {"as": "receivable"}
    ten = begins(100000, thing("crate", 10, 8000))
    return [
        ("sold-nobody-noted-when", [crates, away(at=None, seen=DAY), buys("back", 3 * DAY, "crate", 10, 15000), left(50)], shop, {**ends("shop", 0, 0, 20000 - 15000)}),
        ("given-nobody-noted-when", [crates, uses("away", None, "crate", 10, "aid", party="kestrel", purpose="shop", seen=DAY), buys("back", 3 * DAY, "crate", 10, 6000), left(50)], shop, {**ends("shop", -6000, 0, 0)}),
        ("back-nobody-noted-when", [crates, away(at=DAY), buys("back", None, "crate", 10, 15000, seen=6 * DAY), left(30)], shop, {**ends("shop", 20000 - 15000, 20000 - 8000, 20000 - 8000, firm=True)}),
        ("goes-back-to-its-seller", [plates, buys("ten", DAY, "plate", 10, 1000, party="vega"), sells("goes-back", 2 * DAY, "plate", 10, 9000), left(10, "plate")], shop, {
            **ends("shop", 9000 - 1000, 9000 - 1000, 9000 - 1000, firm=True), "purposes/shop/case/returnGains": 8000, "purposes/shop/case/sales": 8000, "position/stock/closing": 10000}),
        ("the-purchase-is-typed", [plates, buys("ten", DAY, "plate", 10, 1000, party="vega", evidence=[]), sells("goes-back", 2 * DAY, "plate", 10, 9000), left(10, "plate")], shop, {
            **ends("shop", 9000 - 10000, 9000 - 1000, 9000 - 1000, firm=False)}),
        ("bought-nobody-noted-when", [plates, earns("guests", HOUR, 5000), buys("ten", None, "plate", 10, 1000, party="vega", seen=DAY), sells("goes-back", 2 * DAY, "plate", 10, 9000), left(0, "plate")], shop, {
            **ends("shop", 5000 + 9000 - 10000, 5000 + 9000 - 10000, 5000 + 9000 - 1000, firm=True)}),
        ("a-friend-sells-back", [ten, sells("on-credit", DAY, "crate", 10, 10000, party="pilot-5", by=owed), buys("half-back", 3 * DAY, "crate", 5, 3000, party="pilot-5", purpose="order-1"),
                                 purse(7 * DAY, 97000), left(5)], rules(SHOP, ORDER), {
            **ends("shop", 5000 - 4000 - 10000, 5000 - 4000, 5000 - 4000), **ends("order-1", 0, 5000 - 3000, 5000 - 3000), **ends("earned", 1000 + 2000 - 10000, 1000 + 2000, 1000 + 2000),
            "purposes/order-1/case/returnGains": 2000, "purposes/order-1/case/sales": 2000}),
        ("a-friend-buys-back", [begins(100000), buys("ten", DAY, "plate", 10, 10000, party="pilot-5"), sells("goes-back", 2 * DAY, "plate", 10, 15000, party="pilot-5", by=owed), purse(7 * DAY, 90000), left(0, "plate")], shop, {
            **ends("shop", 5000 - 15000, 5000, 5000, firm=False), "purposes/shop/case/returnGains": 5000}),
        ("at-another-station", [plates, sells("here", DAY, "plate", 10, 20000), buys("there", 3 * DAY, "plate", 10, 21000, party="vega", place="borealis"), purse(7 * DAY, 99000),
                                left(0, "plate"), looks("far-shelf", 7 * DAY, "borealis", plate=10)], shop, {
            **ends("shop", 20000 - 10000, 20000 - 10000, 20000 - 10000, firm=True), "performance/sales/amount": 20000}),
        ("a-friend-at-another-station", [plates, sells("here", DAY, "plate", 10, 20000, party="pilot-5"), buys("there", 3 * DAY, "plate", 10, 21000, party="pilot-5", place="borealis"), purse(7 * DAY, 99000),
                                         left(0, "plate"), looks("far-shelf", 7 * DAY, "borealis", plate=10)], shop, {
            **ends("shop", 20000 - 21000, 20000 - 21000, 20000 - 21000, firm=True), "performance/sales/amount": 0, "position/stock/closing": 10000}),
        ("feeds-nobody", [begins(100000), buys("ten", HOUR, "crate", 10, 6000), sells("three", DAY, "crate", 3, 3000, purpose="order-1"), buys("three-back", 3 * DAY, "crate", 3, 2700, party="vega", purpose="order-1"),
                          left(10)], rules(SHOP, ORDER), {
            f"{name}/answer": "quiet", "purposes/shop/case/feeds": False, "verdicts/pays:purpose:order-1/value": 3000 - 2700, "position/stock/closing": 6000}),
        ("comes-back-elsewhere", [plates, sells("here", DAY, "plate", 10, 20000, party="pilot-5"), buys("there", 2 * DAY, "plate", 10, 21000, party="pilot-5", place="borealis"),
                                  sells("on-there", 3 * DAY, "plate", 10, 11800, place="borealis", evidence=[]), purse(7 * DAY, 110800), left(0, "plate"), looks("far-shelf", 7 * DAY, "borealis", plate=0)], shop, {
            **ends("shop", 20000 - 21000, 20000 - 21000 + 11800 - 10000, 20000 - 21000 + 11800 - 10000), "doubts/asserted|-|-|shop/shifts/solvent/low": 10000 - 11800, "verdicts/solvent/together/low": 0})]


@story
def at_the_dock():
    places, hold = [*STATIONS, HOLD], "hold:pilot-1"
    loads = event("loads", "move", HOUR, {"goods": [thing("plate", 10)], "from": {"place": "aurora"}, "to": {"place": hold}})
    first, quotes = begins(100000, thing("plate", 10, 10000)), [bid("plate", 900, 100, day) for day in (1, 3, 7)]
    sold = sells("to-vega", DAY, "plate", 10, 20000)
    back = lambda **more: buys("from-vega", item="plate", units=10, amount=21000, party="vega", to=hold, **more)
    return [
        ("out-of-the-hold", [first, loads, sells("to-a-friend", DAY, "plate", 10, 20000, party="pilot-5", out_of=hold)], rules(SHOP, places=places, quotes=quotes), {
            "friends/related|pilot-5|sales|plate|sold/priced": 10, "friends/related|pilot-5|sales|plate|sold/above": 20000 - 9000, **ends("shop", 9000 - 10000, 20000 - 10000, 20000 - 10000, firm=False)}),
        ("into-the-hold", [first, sold, back(at=3 * DAY)], rules(SHOP, places=places, quotes=quotes), {"performance/sales/amount": 0, **ends("shop", 20000 - 21000, 20000 - 21000, 20000 - 21000, firm=True)}),
        ("into-the-hold-nobody-noted-when", [first, sold, back(at=None, seen=3 * DAY)], rules(SHOP, places=places, quotes=quotes), {**ends("shop", 20000 - 21000, 20000 - 10000, 20000 - 10000, firm=False)})]


@story
def a_right():
    take = lambda amount: event("berth", "begin", DAY, {"as": "right", "cash": [{"place": "treasury", "amount": str(amount)}]}, lot="berth-1", place="aurora", party="kestrel", purpose="shop")
    pass_on = lambda amount, party: event("passed-on", "sell", 3 * DAY, {"plant": [{"lot": "berth-1", "amount": str(amount)}], "by": [PURSE]}, place="aurora", party=party, purpose="shop")
    case, shop = "purposes/shop/case", rules(SHOP)
    return [
        ("bought", [begins(100000), take(8000)], shop, {f"{case}/sales": 0, f"{case}/rightsSales": 0, "verdicts/pays:purpose:shop/answer": "quiet", "position/rights/closing": 8000}),
        ("sold-to-another", [begins(100000), take(8000), pass_on(12000, "vega")], shop, {f"{case}/rightsSales": 12000, f"{case}/sales": 12000, **ends("shop", 4000, 4000, 4000, answer="yes", firm=True)}),
        ("sold-for-less", [begins(100000), take(8000), pass_on(5000, "vega")], shop, {f"{case}/rightsSales": 5000, **ends("shop", -3000, -3000, -3000, answer="no", firm=True)}),
        ("given-back", [begins(100000), take(8000), pass_on(12000, "kestrel")], shop, {f"{case}/rightsSales": 0, f"{case}/returnGains": 4000, **ends("shop", 4000, 4000, 4000, answer="yes", firm=True)})]


@story
def just_its_cost():
    helped = event("patron", "collect", HOUR, {"from": [{"as": "support", "amount": "500"}], "to": [PURSE]}, place="aurora", party="kestrel", purpose="shop")
    typed = [begins(100000), helped, buys("plates", DAY, "plate", 10, 8000), sells("sale", 2 * DAY, "plate", 10, 7600, evidence=[]), looks("shelf", 7 * DAY, "aurora", plate=0)]
    nameless = [begins(100000), buys("plates", DAY, "plate", 10, 8000), sells("sale", 2 * DAY, "plate", 10, 8000, purpose=None), looks("shelf", 7 * DAY, "aurora", plate=0)]
    row = "doubts/no-purpose|-|-|shop/shifts/pays:purpose:shop"
    return [
        ("a-typed-sale", typed, rules(SHOP), {**ends("shop", 500 - 400, 500 - 400, 500, answer="yes", firm=False), "doubts/asserted|-|-|shop/shifts/pays:purpose:shop/fewer": 7600}),
        ("for-nobody", nameless, rules(SHOP), {**ends("shop", 0, 0, 0, firm=False), f"{row}/more": 8000, f"{row}/low": 0, f"{row}/high": 0})]


@story
def owes_more_than_it_paid():
    bill = lambda amount: {"as": "receivable", "lot": "bill-1", "amount": str(amount)}
    first, day = begins(100000, thing("plate", 10, 8000)), 6 * DAY
    sold = lambda *by, **more: event("sale", "sell", more.pop("at", day), {"goods": [thing("plate", 10, 50000)], "by": list(by)}, place="aurora", party="vega", purpose="shop", **more)
    before = lambda key, amount, **more: earns(key, DAY, amount, party="vega", purpose="order-1", **more)
    ship = lambda kind, at, amount, by, party: event(f"{kind}-ship", kind, at, {"plant": [{"lot": "ship-1", "item": "hauler", "amount": str(amount)}], "by": [by]}, place="aurora", party=party, purpose="shop")
    berth = event("berth", "begin", DAY, {"as": "right", "cash": [{"place": "treasury", "amount": "8000"}]}, lot="berth-1", place="aurora", party="kestrel", purpose="shop")
    pass_on = event("passed-on", "sell", day, {"plant": [{"lot": "berth-1", "amount": "12000"}], "by": [bill(12000)]}, place="aurora", party="vega", purpose="shop")
    count = lambda amount, plates=0: [purse(7 * DAY, amount), looks("shelf", 7 * DAY, "aurora", plate=plates)]
    both, shop, vega, owes = rules(SHOP, ORDER), rules(SHOP), "trust/vega/", "doubts/outsider-owes|-|-|-|vega"
    told = lambda owing, spent, rest: {f"{vega}owesForSales": owing, f"{vega}paidForSales": spent, f"{vega}rest": rest, f"{owes}/amount": rest or None}
    return [
        ("never-paid", [first, sold(bill(50000)), *count(100000)], shop, {
            **ends("shop", 42000 - 50000, 42000, 42000, answer="yes", firm=False), **ends("earned", 42000 - 50000, 42000, 42000), **ends("without-friends", 42000 - 50000, 42000, 42000),
            **ends("solvent", 100000, 150000, 150000), **ends("pays-debts", 100000, 100000, 100000), **told(50000, 0, 50000), "status": "provisional"}),
        ("paid-a-little-before", [first, before("guest", 500), sold(bill(50000)), *count(100500)], both, {
            **ends("shop", -8000, 42000, 42000, firm=False), **ends("earned", 500 + 42000 - 50000, 42500, 42500), **ends("order-1", 500, 500, 500, firm=True), **told(50000, 500, 50000)}),
        ("paid-as-much", [first, before("one", 30000), before("two", 20000), sold(bill(50000)), *count(150000)], both, {
            **ends("shop", 42000, 42000, 42000, firm=True), **ends("solvent", 200000, 200000, 200000, firm=True), **told(50000, 50000, 0), "status": "closed"}),
        ("only-typed", [first, before("typed", 60000, evidence=[]), sold(bill(50000)), *count(160000)], both, {
            **ends("shop", -8000, 42000, 42000, firm=False), **ends("earned", 60000 + 42000 - 60000 - 50000, 102000, 102000), **told(50000, 0, 50000)}),
        ("pays-in-time", [first, sold(bill(50000)), *count(100000), event("paid", "collect", 7 * DAY + HOUR, {"from": [bill(50000)], "to": [{**PURSE, "amount": "50000"}]}, party="vega")], shop, {
            **ends("shop", 42000, 42000, 42000, firm=True), f"{vega}rest": None, owes: None, "status": "closed"}),
        ("pays-two-fifths", [first, sold({**PURSE, "amount": "20000"}, bill(30000)), *count(120000)], shop, {
            **ends("shop", 42000 - 30000, 42000, 42000, answer="yes", firm=True), **ends("solvent", 120000, 150000, 150000, firm=True), **told(30000, 20000, 30000), f"{owes}/why": "amount", "status": "provisional"}),
        ("pays-three-fifths", [first, sold({**PURSE, "amount": "30000"}, bill(20000)), *count(130000)], shop, {**ends("shop", 42000, 42000, 42000, firm=True), **told(20000, 30000, 0), "status": "closed"}),
        ("a-typed-sale", [first, sold(bill(50000), evidence=[]), *count(100000)], shop, {
            **ends("shop", -8000, 42000, 42000, firm=False), **ends("solvent", 100000, 150000, 150000), **told(50000, 0, 50000), "doubts/asserted|-|-|shop/shifts/pays:purpose:shop": None}),
        ("a-ship", [begins(108000), ship("buy", DAY, 8000, PURSE, "kestrel"), ship("sell", day, 50000, bill(50000), "vega"), purse(7 * DAY, 100000)], shop, {
            **ends("shop", -8000, 42000, 42000, firm=False), **ends("earned", -8000, 42000, 42000), **told(50000, 0, 50000), f"{vega}unpaid/0/line": "disposal-gains", f"{vega}unpaid/0/amount": 50000}),
        ("a-right", [begins(100000), berth, pass_on, purse(7 * DAY, 92000)], shop, {
            **ends("shop", 4000 - 12000, 4000, 4000, firm=False), **ends("solvent", 92000, 104000, 104000), **told(12000, 0, 12000), f"{vega}unpaid/0/line": "disposal-gains", f"{vega}unpaid/0/amount": 4000,
            f"{vega}unpaid/1/line": "uncollectible", f"{vega}unpaid/1/amount": 8000}),
        ("the-goods-came-back", [first, sold(bill(50000), at=2 * DAY), buys("back", 4 * DAY, "plate", 10, 6000, party="vega"), *count(94000, 10)], rules(SHOP, quotes=[bid("plate", 900, 10, 7)]), {
            "performance/sales/amount": 0, "performance/disposal-gains/amount": 44000, "position/stock/closing": 8000, **ends("shop", 44000 - 50000, 44000, 44000, answer="yes", firm=False),
            **ends("solvent", 94000 + 8000, 94000 + 50000 + 8000, 94000 + 50000 + 8000), **told(50000, 0, 50000), f"{vega}unpaid/0/fair": 44000, f"{vega}unpaid/1/amount": 6000})]


@story
def out_of_sight():
    first, shop, guests = begins(100000), rules(SHOP), earns("guests", 2 * DAY, 2000)
    order = event("order", "begin", DAY, {"as": "bid", "cash": [{"place": "treasury", "amount": "90000"}]}, lot="order-7", place="aurora", purpose="shop")
    held = lambda amount: {"lot": "order-7", "amount": str(amount)}
    cash = lambda *held: event("purse", "count", 7 * DAY, {"cash": [{"place": "treasury", "amount": "12000"}, *held]})
    typed = event("typed", "count", 7 * DAY, {"cash": [held(90000)]}, evidence=[])
    inside = lambda item, units, lot: event("inside", "count", 7 * DAY, {"goods": [thing(item, units, lot=lot)]})
    leaves = lambda kind, **more: event("leaves", "begin", 5 * DAY, {"as": kind, "goods": [thing("plate", 8)], "from": {"place": "aurora"}, **({"makes": [thing("lamp", 1)]} if kind == "job" else {})},
                                        lot="lot-7", place="aurora", purpose="order-1", **more)
    away = lambda kind, *more, **who: [first, buys("plates", DAY, "plate", 10, 10000), leaves(kind, **who), purse(7 * DAY, 90000), looks("shelf", 7 * DAY, "aurora", plate=2), *more]
    begin = lambda kind, lot, **data: event("begins", "begin", 2 * DAY, {"as": kind, **data}, lot=lot, place="aurora", purpose="order-1")
    pays_in = lambda lot, amount, word: event("pays", "spend", 3 * DAY, {"by": [{**PURSE, "amount": str(amount)}], "into": [{"to": lot, "as": word}]})
    job = [first, buys("ore", DAY, "ore", 10, 10000), begin("job", "job-1", goods=[thing("ore", 10)], **{"from": {"place": "aurora"}}, makes=[thing("plate", 5)]),
           event("works", "use", 3 * DAY, {"goods": [thing("ore", 10)], "from": {"lot": "job-1"}}, lot="job-1"), pays_in("job-1", 500, "fee"), purse(7 * DAY, 89500), looks("shelf", 7 * DAY, "aurora", ore=0)]
    yard = [first, buys("plates", DAY, "plate", 10, 10000), begin("build", "slip-1", makes=[thing("hauler", 1)]),
            event("works", "use", 3 * DAY, {"goods": [thing("plate", 10)], "from": {"place": "aurora"}, "into": [{"to": "slip-1"}]}), pays_in("slip-1", 1000, "labor"),
            purse(7 * DAY, 89000), looks("shelf", 7 * DAY, "aurora", plate=0)]
    berth = [first, event("berth", "begin", DAY, {"as": "right", "cash": [{"place": "treasury", "amount": "8000"}]}, lot="berth-1", place="aurora", party="kestrel", purpose="shop"), purse(7 * DAY, 92000)]
    both = rules(SHOP, ORDER, quotes=[bid("plate", 3000, 10, 7), bid("lamp", 9000, 1, 7)])
    bill, work, yards, right = "counts/cr|aurora|order-7|set-aside/", "counts/count|aurora|job-1|in-work/", "counts/count|aurora|slip-1|in-work/", "counts/count|-|berth-1|right/"
    unseen = {**ends("shop", -8000, 0, 0, firm=False), **ends("order-1", 0, 0, 0, firm=True), **ends("solvent", 92000, 100000, 100000), "counts/item:plate|aurora|lot-7|set-aside/state": "missing",
              "counts/item:plate|aurora|lot-7|set-aside/cost": 8000, "doubts/uncounted|aurora|plate|order-1|-|lot-7/amount": 8, "status": "provisional"}
    sure = lambda name, value, worth: {**ends(name, value, value, value, firm=True), **ends("solvent", worth, worth, worth), "status": "closed"}
    return [
        ("an-order-that-nobody-saw", [first, order, guests, cash()], shop, {
            **ends("shop", 2000 - 90000, 2000, 2000, answer="yes", atLow="no", firm=False), **ends("earned", 2000 - 90000, 2000, 2000), **ends("solvent", 102000 - 90000, 102000, 102000),
            **ends("pays-debts", 12000, 12000, 12000, firm=True), f"{bill}state": "missing", f"{bill}cost": 90000, "doubts/uncounted|aurora|-|shop|-|order-7/amount": 90000, "status": "provisional"}),
        ("an-order-on-the-list", [first, order, guests, cash(held(90000))], shop, {**sure("shop", 2000, 102000), f"{bill}state": "agrees", f"{bill}counted": 90000}),
        ("an-order-that-somebody-typed", [first, order, guests, cash(), typed], shop, {
            **ends("shop", 2000 - 90000, 2000, 2000, firm=False), **ends("solvent", 12000, 102000, 102000), f"{bill}state": "missing", f"{bill}entries/0": "typed"}),
        ("an-order-that-is-gone", [first, order, guests, cash(held(0))], shop, {
            **ends("shop", 2000 - 90000, 2000, 2000, answer="yes", atLow="no", firm=False), **ends("solvent", 12000, 12000, 102000), f"{bill}state": "differs", f"{bill}difference": -90000,
            "doubts/unidentified-payment|aurora|-|shop|-|order-7/amount": 90000}),
        ("on-a-trip", away("run"), both, unseen),
        ("on-a-trip-and-counted", away("run", inside("plate", 8, "lot-7")), both, sure("shop", 0, 100000)),
        ("with-a-carrier", away("parcel", party="kestrel"), both, unseen),
        ("on-offer", away("ask"), both, unseen),
        ("waits-for-a-job", away("job"), both, unseen),
        ("in-a-job", job, both, {
            **ends("order-1", -10500, 0, 0, firm=False), **ends("shop", 0, 0, 0, firm=True), **ends("solvent", 89500, 100000, 100000), f"{work}state": "missing", f"{work}cost": 10500, f"{work}books": 1}),
        ("in-a-job-on-the-list", [*job, inside("plate", 5, "job-1")], both, {**sure("order-1", 0, 100000), f"{work}state": "agrees", f"{work}counted": 1}),
        ("in-a-job-that-is-gone", [*job, inside("plate", 0, "job-1")], both, {
            **ends("order-1", -10500, 0, 0, firm=False), **ends("shop", 0, 0, 0, firm=True), **ends("solvent", 89500, 89500, 100000), f"{work}state": "differs", f"{work}books": 0, f"{work}difference": -1,
            "doubts/missing-goods|aurora|plate|-|-|job-1/amount": 10500, "doubts/unpriced-cost": None}),
        ("in-the-yard", yard, both, {**ends("order-1", -11000, 0, 0, firm=False), **ends("solvent", 89000, 100000, 100000), f"{yards}state": "missing", f"{yards}cost": 11000}),
        ("in-the-yard-and-seen", [*yard, inside("hauler", 1, "slip-1")], both, {**sure("order-1", 0, 100000), f"{yards}state": "agrees"}),
        ("a-right-that-nobody-saw", berth, shop, {**ends("shop", -8000, 0, 0, firm=False), **ends("solvent", 92000, 100000, 100000), f"{right}state": "missing", f"{right}cost": 8000}),
        ("a-right-on-the-list", [*berth, inside("berth", 1, "berth-1")], shop, {**sure("shop", 0, 100000), f"{right}state": "agrees"})]


def files():
    out = {}
    for name, make in STORIES.items():
        for part, events, told, expect in make():
            stem = f"{name}/{part}."
            out[f"{stem}events.ndjson"], out[f"{stem}policy.json"] = lines(events), page(told)
            values = {key: value if value is None or isinstance(value, (bool, str)) else str(value) for key, value in expect.items()}
            out[f"{stem}expect.json"] = page({"journal": f"{part}.journal.ndjson", "values": values})
    return out


def book(program, events, rules):
    return subprocess.run([program, "book", str(events), str(rules)], capture_output=True, text=True)


def journals(program):
    out, home = {}, pathlib.Path(tempfile.mkdtemp())
    for path, text in files().items():
        (home / path.replace("/", "-")).write_text(text)
    for path in (path for path in files() if path.endswith(".events.ndjson")):
        stem = path.removesuffix(".events.ndjson")
        done = book(program, *(home / f"{stem.replace('/', '-')}.{end}" for end in ("events.ndjson", "policy.json")))
        if done.returncode:
            sys.exit(f"{stem}: {done.stderr or done.stdout}")
        out[f"{stem}.journal.ndjson"] = done.stdout
    return out
