"""Write the examples of gaiap close, with numbers worked out by hand: python3 examples/close/make.py"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DAY, HOUR = 86_400_000, 3_600_000
ORE, PLATE, FUEL, HAULER, SMELTER = 100, 300, 500, 70_000, 200_000
TILL, START = "asset:cash place=treasury", "equity:opening"
FOUND, MISSING = "equity:unidentified:found", "equity:unidentified:missing"
PLACES = {"treasury": "account", "foundry": "refinery", "aurora": "station"}
PARTIES = {"pilot-1": "member", "pilot-2": "member", "pilot-3": "member", "vega": "independent", "kestrel": "independent"}
CASES = {}


def case(write):
    CASES[write.__name__.replace("_", "-")] = write
    return write


def end(text):
    account, *names = text.split()
    pairs = (name.split("=") for name in names)
    return {"account": account, **{key: None if value == "-" else value for key, value in pairs}}


def move(amount, unit, source, target, clears=None, basis="observed"):
    return {"unit": unit, "amount": str(amount), "from": end(source), "to": end(target), "basis": basis, "clears": clears}


def credits(amount, source, target, **more):
    return move(amount, "cr", source, target, **more)


def units(item, amount, source, target):
    return move(amount, f"item:{item}", source, target)


def entry(key, kind, day, *moves, known=None, entity="lantern", **at):
    time, told = str(round(day * DAY)), str(round((day if known is None else known) * DAY))
    return {"format": "gaiap-ledger/2", "entity": entity, "source": "books", "epoch": "s1", "id": key, "kind": kind,
            "effectiveMs": time, "observedMs": told, "admittedMs": told, "revision": 1, "corrects": None,
            "evidence": [f"record:{key}"], "at": at, "moves": list(moves)}


def goods(item, amount, cost, place, basis="observed"):
    return (units(item, amount, f"in:opening place={place}", f"held:free place={place}"),
            credits(cost, START, f"asset:stock place={place} item={item}", basis=basis))


def asset(item, lot, cost, place="foundry"):
    names = f"place={place} lot={lot}"
    return units(item, 1, f"in:opening place={place}", f"held:service {names}"), credits(cost, START, f"asset:plant {names} item={item}")


def bought(item, amount, cost, by=TILL):
    return credits(cost, by, f"asset:stock item={item}"), units(item, amount, "in:bought", "held:free")


def sold(amount, price, cost, by=TILL, item="plate"):
    return (credits(amount * price, f"revenue:goods item={item}", by), units(item, amount, "held:free", "out:sold"),
            credits(amount * cost, f"asset:stock item={item}", f"expense:goods item={item}"))


def seen(amount, place, item=None, before=0, lot=None):
    names = f"memo:counted place={place}" + (f" item={item}" if item else "") + (f" lot={lot}" if lot else "")
    ends = ("memo:contra", names) if amount > before else (names, "memo:contra")
    level = [move(abs(amount - before), f"item:{item}" if item else "cr", *ends)] if amount != before else []
    return move(1, "count", "memo:contra", names), *level


def opens(kind, lot):
    return move(1, "count", f"memo:contra lot={lot}", f"memo:open:{kind} lot={lot}")


def due(lot, party, day):
    return move(day * DAY, "clock", f"memo:contra lot={lot}", f"memo:due lot={lot} party={party}")


def works(key, day, pilot, ship=None, **acts):
    lot = f" lot={ship}" if ship else ""
    return entry(key, "work", day, *(move(hours * HOUR, "ms", "time:available", f"time:{act}{lot}") for act, hours in acts.items()), actor=pilot)


def span(first, last, known):
    return {"fromMs": str(first * DAY), "toMs": str(last * DAY), "knownByMs": str(known * DAY)}


def policy(last, known=None, prior=None, first=0, parties=PARTIES, entity="lantern", **more):
    return {"format": "gaiap-policy/1", "entity": entity, "period": span(first, last, known or last), "prior": span(*prior) if prior else None,
            "materiality": "1000", "places": [{"id": place, "parent": None, "kind": kind} for place, kind in PLACES.items()],
            "parties": [{"id": party, "kind": kind} for party, kind in parties.items()], **more}


@case
def gaps():
    fuel, toll = 80 * FUEL, 2_500
    journal = [
        entry("start", "open", 0, credits(200_000, START, TILL), *goods("plate", 100, 30_000, "aurora")),
        entry("fuel-1", "buy", 1, *bought("fuel", 80, fuel), place="foundry", party="kestrel", actor="pilot-1"),
        entry("sale-1", "sell", 2, *sold(100, 1_200, PLATE), place="aurora", party="vega", actor="pilot-2"),
        entry("count-1", "count", 3, credits(toll, TILL, f"{MISSING} place=treasury"), *seen(277_500, "treasury")),
        entry("count-2", "count", 7, credits(600, f"{FOUND} place=treasury", TILL), *seen(278_100, "treasury", before=277_500),
              credits(2 * FUEL, "asset:stock place=foundry item=fuel", f"{MISSING} place=foundry item=fuel"),
              units("fuel", 2, "held:free place=foundry", "out:missing place=foundry"), *seen(78, "foundry", "fuel"), *seen(0, "aurora", "plate")),
        entry("toll-1", "apply", 3, credits(toll, f"{MISSING} place=treasury", "expense:fee", clears="count-1:0"), known=8, place="aurora", actor="pilot-2")]
    both = {
        "liquidity": {"opening": 200_000, "closing": 200_000 - fuel + 120_000 - toll + 600},
        "position/stock": {"opening": 30_000, "closing": 30_000 + fuel - 30_000 - 1_000},
        "counts/credits|treasury": {"books": 278_100, "counted": 278_100, "difference": 600, "state": "differs"},
        "counts/goods|fuel|foundry": {"books": 78, "counted": 78, "difference": -2, "cost": 39_000, "state": "differs"},
        "resources/fuel|foundry": {"in": {"bought": 80}, "out": {"unexplained-loss": 2}, "closing": 78}}
    first = {
        **both, "status": "unsure", "result": {"status": "unsure", "net": 90_000},
        "trust": {"status": "unsure", "gaps": toll + 600 + 1_000, "received": 120_600, "paid": 42_500, "share": 252, "limit": 100,
                  "credits": {"found": 600, "missing": toll}, "goods": {"found": 0, "missing": 1_000}},
        "position/unidentified": {"closing": 600 - toll - 1_000, "gross": {"in": 600, "out": 3_500}},
        "cash/unidentified|unidentified": {"in": 600, "out": toll}, "liquidity/unidentified": 600 - toll,
        "equity/closing": {"amount": 230_000 + 90_000 - 2_900},
        "questions/0": {"kind": "missing", "unit": "cr", "worth": toll, "place": "treasury", "sinceMs": None, "seenMs": 3 * DAY, "whom": ["pilot-2", "pilot-1"]},
        "questions/1": {"kind": "missing", "item": "fuel", "amount": 2, "worth": 1_000, "place": "foundry", "whom": ["pilot-1"]},
        "questions/2": {"kind": "found", "unit": "cr", "worth": 600, "sinceMs": 3 * DAY, "seenMs": 7 * DAY, "whom": []}, "questions/3": None}
    again = {
        **both, "status": "sound", "result": {"net": 90_000 - toll, "prior": {"then": {"net": 90_000}, "now": {"net": 87_500}}},
        "trust": {"gaps": 1_600, "share": 99, "credits": {"found": 600, "missing": 0}}, "performance/fees": {"amount": toll},
        "position/unidentified": {"closing": -400, "gross": {"in": 600, "out": 1_000}},
        "cash/unidentified|unidentified": {"in": 600, "out": 0}, "cash/operating|fees": {"out": toll},
        "equity/unidentified": {"amount": -400, "prior": {"then": -2_900, "now": -400}}, "equity/closing": {"amount": 230_000 + 87_500 - 400},
        "questions/0": {"item": "fuel"}, "questions/1": {"kind": "found"}, "questions/2": None}
    return journal, {"first": (policy(7), first), "again": (policy(7, known=9, prior=(0, 7, 7)), again)}


@case
def counts():
    wallet = "asset:cash place=wallet:pilot-1"
    journal = [
        entry("start", "open", 0, credits(100_000, START, TILL), credits(5_000, START, "asset:cash place=aurora-till"), credits(3_000, START, wallet),
              *goods("plate", 110, 33_000, "aurora"), *goods("ore", 50, 5_000, "foundry"), *goods("fuel", 4, 2_000, "foundry")),
        entry("count-1", "count", 1, *seen(3_000, "wallet:pilot-1"), *seen(50, "foundry", "ore")),
        entry("sale-1", "sell", 2, *sold(100, 1_200, PLATE), place="aurora", party="vega", actor="pilot-2"),
        entry("ore-1", "buy", 4, *bought("ore", 20, 4_000), place="foundry", party="kestrel", actor="pilot-3"),
        entry("count-2", "count", 7, *seen(216_000, "treasury"), credits(PLATE, "asset:stock place=aurora item=plate", f"{MISSING} place=aurora item=plate"),
              units("plate", 1, "held:free place=aurora", "out:missing place=aurora"), *seen(9, "aurora", "plate"))]
    expect = {
        "status": "sound", "trust": {"gaps": PLATE, "received": 120_000, "paid": 4_000, "share": 25},
        "trust/counted/credits": {"books": 224_000, "counted": 216_000, "firstMs": DAY, "lastMs": 7 * DAY},
        "trust/counted/goods": {"books": 2_700 + 9_000 + 2_000, "counted": 2_700},
        "counts/credits|treasury": {"state": "agrees", "difference": 0}, "counts/credits|aurora-till": {"state": "never", "counted": None, "difference": None},
        "counts/credits|wallet:pilot-1": {"state": "old", "countedMs": DAY},
        "counts/goods|plate|aurora": {"state": "differs", "books": 9, "counted": 9, "difference": -1},
        "counts/goods|ore|foundry": {"state": "old", "books": 70, "counted": 50, "cost": 9_000}, "counts/goods|fuel|foundry": {"state": "never"},
        "questions/0": {"kind": "uncounted", "place": "foundry", "worth": 11_000, "sinceMs": None, "names": ["ore", "fuel"], "whom": ["pilot-3"]},
        "questions/1": {"kind": "uncounted", "place": "aurora-till", "worth": 5_000, "names": ["credits"], "whom": []},
        "questions/2": {"kind": "uncounted", "place": "wallet:pilot-1", "worth": 3_000, "sinceMs": DAY, "whom": ["pilot-1"]},
        "questions/3": {"kind": "missing", "item": "plate", "worth": PLATE, "whom": ["pilot-2"]}, "questions/4": None}
    return journal, {"": (policy(7), expect)}


@case
def open_jobs():
    free, away = "asset:stock place=foundry item={0} lot=-", "asset:stock place=foundry item={0}"
    busy = lambda lot: move(1, "count", f"memo:contra lot={lot}", f"memo:open:busy lot={lot}")
    journal = [
        entry("start", "open", 0, credits(100_000, START, TILL), *goods("ore", 200, 20_000, "foundry"), *goods("plate", 100, 30_000, "foundry"),
              *goods("fuel", 20, 10_000, "foundry"), *asset("hauler", "ship:hauler-1", HAULER), *asset("smelter", "smelter-1", SMELTER)),
        entry("trip-1-start", "begin", 1, opens("run", "trip-1"), busy("ship:hauler-1"), credits(10_000, free.format("fuel"), "asset:wip:fuel"),
              units("fuel", 20, "held:free lot=-", "out:used"), place="foundry", lot="trip-1", actor="pilot-1"),
        works("trip-1-hours", 1, "pilot-1", "ship:hauler-1", work=2),
        entry("crates-1-start", "begin", 5, opens("custody", "crates-1"), units("medicine", 30, "custody:owner", "held:custody"),
              place="aurora", lot="crates-1", party="vega", actor="pilot-2"),
        entry("crates-1-part", "yield", 6, units("medicine", 20, "held:custody", "custody:owner"), place="aurora", lot="crates-1", party="vega", actor="pilot-2"),
        entry("parcel-1-start", "begin", 8, opens("parcel", "parcel-1"), credits(40 * PLATE, free.format("plate"), away.format("plate")),
              units("plate", 40, "held:free lot=-", "held:away"), credits(2_000, TILL, "asset:restricted"),
              place="foundry", lot="parcel-1", party="kestrel", actor="pilot-2"),
        entry("plates-7-start", "begin", 9, opens("job", "plates-7"), busy("smelter-1"), units("plate", 50, "memo:contra", "memo:open:product:plate-from-ore"),
              credits(100 * ORE, free.format("ore"), away.format("ore")), units("ore", 100, "held:free lot=-", "held:reserved"),
              credits(5_000, TILL, "asset:wip:fee"), place="foundry", lot="plates-7", actor="pilot-3"),
        entry("sale-9-asked", "begin", 9.5, opens("unresolved", "sale-9"), credits(10 * PLATE, free.format("plate"), away.format("plate")),
              units("plate", 10, "held:free lot=-", "held:reserved"), place="foundry", lot="sale-9", actor="pilot-2"),
        entry("count-1", "count", 10, *seen(93_000, "treasury"), *seen(100, "foundry", "ore"), *seen(50, "foundry", "plate"), *seen(0, "foundry", "fuel"))]
    expect = {
        "status": "sound", "result": {"net": 0}, "position/cash": {"closing": 100_000 - 2_000 - 5_000}, "position/restricted": {"closing": 2_000},
        "position/stock": {"closing": 50_000}, "position/work-in-progress": {"closing": 10_000 + 5_000}, "position/plant": {"closing": 270_000},
        "jobs/trip-1": {"kind": "run", "state": "unfinished", "cost": 10_000, "with": "ship:hauler-1", "sinceMs": DAY, "lastMs": DAY, "actor": "pilot-1"},
        "jobs/parcel-1": {"state": "running", "goods": 12_000, "credits": 2_000, "party": "kestrel", "inside": [{"item": "plate", "units": 40}]},
        "jobs/plates-7": {"state": "running", "cost": 5_000, "goods": 10_000, "with": "smelter-1",
                          "inside": [{"item": "ore", "units": 100}], "makes": [{"item": "plate", "units": 50}]},
        "jobs/sale-9": {"kind": "unresolved", "state": "unresolved", "goods": 3_000, "inside": [{"item": "plate", "units": 10}]},
        "jobs/crates-1": {"kind": "custody", "state": "running", "goods": 0, "inside": [{"item": "medicine", "units": 10}]},
        "custody/medicine|aurora": {"party": "vega", "received": 30, "returned": 20, "closing": 10},
        "resources/plate|foundry": {"closing": 100, "states": {"free": 50, "with-others": 40, "reserved": 10}},
        "questions/0": {"kind": "unseen", "lot": "ship:hauler-1", "worth": HAULER, "sinceMs": DAY, "whom": ["pilot-1"]},
        "questions/1": {"kind": "unfinished", "lot": "trip-1", "worth": 10_000, "sinceMs": DAY, "whom": ["pilot-1"]},
        "questions/2": {"kind": "unresolved", "lot": "sale-9", "worth": 3_000, "whom": ["pilot-2"]}, "questions/3": None}
    return journal, {"": (policy(10), expect)}


@case
def claims():
    bill = "asset:receivable lot={0} party=vega"
    journal = [
        entry("start", "open", 0, credits(50_000, START, TILL), *goods("plate", 110, 33_000, "aurora")),
        entry("bill-1", "sell", 1, *sold(100, 1_200, PLATE, bill.format("bill-1")), due("bill-1", "vega", 3), place="aurora", party="vega", actor="pilot-2"),
        entry("fuel-1", "buy", 2, *bought("fuel", 20, 20 * FUEL, "liability:payable lot=fuel-bill"), place="aurora", party="kestrel", actor="pilot-1"),
        entry("bill-1-part", "pay", 5, credits(50_000, bill.format("bill-1"), TILL), actor="pilot-2"),
        entry("order-1", "begin", 6, opens("contract", "order-1"), units("plate", 50, "memo:contra", "memo:promised"), due("order-1", "vega", 12),
              lot="order-1", party="vega", actor="pilot-2"),
        entry("loan-1", "pay", 7, credits(5_000, TILL, "asset:lent"), due("loan-1", "kestrel", 20), lot="loan-1", party="kestrel", actor="pilot-1"),
        entry("bill-2", "sell", 8, *sold(10, 1_200, PLATE, bill.format("bill-2")), due("bill-2", "vega", 15), place="aurora", party="vega", actor="pilot-2"),
        entry("count-1", "count", 10, *seen(95_000, "treasury"), *seen(20, "aurora", "fuel"), *seen(0, "aurora", "plate"))]
    expect = {
        "status": "sound", "result": {"net": 132_000 - 33_000}, "liquidity": {"closing": 50_000 + 50_000 - 5_000}, "equity/closing": {"amount": 83_000 + 99_000},
        "position/receivables": {"closing": 70_000 + 12_000}, "position/loans": {"closing": 5_000}, "position/payables": {"closing": 10_000},
        "cash/operating|receivables": {"in": 50_000}, "cash/investing|loans": {"out": 5_000},
        "open/owed-to-us|receivables|asset:receivable|bill-1": {"amount": 70_000, "late": 70_000, "sinceMs": DAY, "dueMs": 3 * DAY, "lastMs": 5 * DAY},
        "open/owed-to-us|receivables|asset:receivable|bill-2": {"amount": 12_000, "late": 0, "dueMs": 15 * DAY},
        "open/owed-to-us|loans|asset:lent|loan-1": {"amount": 5_000, "late": 0},
        "open/owed-by-us|payables|liability:payable|fuel-bill": {"amount": 10_000, "late": 10_000, "dueMs": None},
        "open/promised-to-deliver|promised|memo:promised|order-1": {"amount": 50, "unit": "item:plate", "late": 0},
        "ageing/owed-to-us|receivables|cr": {"contracts": 2, "amount": 82_000, "late": 70_000, "ages": {"three-days": 12_000, "month": 70_000}},
        "parties/vega": {"owedToUs": 82_000, "owedByUs": 0, "revenue": 132_000}, "parties/kestrel": {"owedToUs": 5_000, "owedByUs": 10_000},
        "questions/0": {"kind": "late", "worth": 70_000, "party": "vega", "lot": "bill-1", "sinceMs": 3 * DAY, "whom": ["vega"]},
        "questions/1": {"kind": "overdue", "worth": 10_000, "party": "kestrel", "lot": "fuel-bill", "sinceMs": 2 * DAY}, "questions/2": None}
    return journal, {"": (policy(10), expect)}


@case
def late_receipt():
    repair = "asset:receivable lot=repair-1"
    journal = [
        entry("start", "open", 0, credits(100_000, START, TILL), *goods("plate", 10, 3_000, "aurora")),
        entry("sale-1", "sell", 2, *sold(10, 1_200, PLATE), place="aurora", party="vega", actor="pilot-2"),
        entry("repair-1", "earn", 5, credits(2_500, "revenue:service:repair", repair), known=9, place="aurora", party="kestrel", actor="pilot-3"),
        entry("count-1", "count", 7, *seen(112_000, "treasury"), *seen(0, "aurora", "plate")),
        entry("fuel-1", "buy", 10, *bought("fuel", 20, 20 * FUEL), place="aurora", party="kestrel", actor="pilot-1"),
        entry("repair-1-paid", "pay", 12, credits(2_500, repair, TILL), party="kestrel", actor="pilot-3"),
        entry("count-2", "count", 14, *seen(104_500, "treasury", before=112_000), *seen(20, "aurora", "fuel"))]
    first = {"status": "sound", "prior": None, "result": {"net": 9_000}, "equity/corrections": {"amount": None}, "equity/closing": {"amount": 112_000},
             "notes/later": {"amount": 2_500, "names": ["repair-1"]}}
    second = {
        "status": "sound", "rules/prior": {"status": "sound"}, "result": {"net": 0, "prior": {"then": {"net": 9_000}, "now": {"net": 11_500}}},
        "equity/opening": {"amount": 112_000}, "equity/corrections": {"amount": 2_500, "entries": ["repair-1"]},
        "equity/closing": {"amount": 114_500, "prior": {"then": 112_000, "now": 114_500}},
        "position/receivables": {"opening": 2_500, "closing": 0, "prior": {"then": 0, "now": 2_500}},
        "performance/services": {"amount": 0, "prior": {"then": 0, "now": 2_500}}, "notes/corrections": {"amount": 2_500},
        "liquidity": {"opening": 112_000, "closing": 112_000 - 10_000 + 2_500}}
    return journal, {"week-1": (policy(7), first), "week-2": (policy(14, first=7, prior=(0, 7, 7)), second, "week-1")}


@case
def losses():
    smelter = "place=foundry lot=smelter-1 item=smelter"
    journal = [
        entry("start", "open", 0, credits(50_000, START, TILL), *goods("plate", 10, 3_000, "foundry"),
              *asset("hauler", "ship:hauler-1", HAULER), *asset("smelter", "smelter-1", SMELTER)),
        entry("cover-1", "spend", 1, credits(1_000, TILL, "expense:premium"), party="insurer", actor="pilot-1"),
        entry("raid", "lose", 2, credits(3_000, "asset:stock item=plate lot=-", "expense:loss:pirates item=plate"), units("plate", 10, "held:free lot=-", "out:lost"),
              credits(HAULER, "asset:plant item=hauler", "expense:loss:pirates item=hauler"), units("hauler", 1, "held:service", "out:lost"),
              place="foundry", lot="ship:hauler-1", actor="pilot-2"),
        entry("claim-1", "begin", 3, opens("claim", "claim-1"), credits(50_000, "memo:contra", "memo:claimed"), due("claim-1", "insurer", 6),
              lot="claim-1", party="insurer", actor="pilot-1"),
        entry("claim-1-part", "earn", 5, credits(40_000, "revenue:recovery", TILL), credits(40_000, "memo:claimed", "memo:contra"),
              lot="claim-1", party="insurer", actor="pilot-1"),
        entry("cracked", "impair", 6, credits(20_000, f"asset:plant {smelter}", f"expense:impairment {smelter}"), actor="pilot-3"),
        entry("count-1", "count", 7, *seen(89_000, "treasury"), *seen(0, "foundry", "plate"))]
    expect = {
        "status": "sound", "result": {"net": -1_000 - 73_000 + 40_000 - 20_000, "repeatable": -1_000, "once": -53_000},
        "result/groups/operating-cost": {"amount": -1_000}, "result/groups/loss": {"amount": -73_000},
        "result/groups/recovery": {"amount": 40_000}, "result/groups/impairment": {"amount": -20_000},
        "performance/casualties": {"amount": 73_000, "repeats": False}, "performance/insurance": {"amount": 1_000, "repeats": True},
        "position/plant": {"closing": 180_000}, "position/stock": {"closing": 0}, "cash/operating|recoveries": {"in": 40_000},
        "equity/opening": {"amount": 323_000}, "equity/closing": {"amount": 323_000 - 54_000},
        "resources/hauler|foundry": {"out": {"lost": 1}, "closing": 0, "cost": {"released": 70_000}}, "resources/plate|foundry": {"out": {"lost": 10}},
        "resources/smelter|foundry": {"closing": 1, "cost": {"closing": 180_000}}, "jobs/claim-1": {"kind": "claim", "state": "running"},
        "open/claimed|claimed|memo:claimed|claim-1": {"amount": 10_000, "late": 10_000}, "notes/once": {"amount": -53_000},
        "questions/0": {"kind": "late", "party": "insurer", "worth": 10_000, "sinceMs": 6 * DAY}, "questions/1": None}
    return journal, {"": (policy(7, parties={**PARTIES, "insurer": "independent"}), expect)}


@case
def members():
    ship = "place=foundry lot=ship:hauler-1"
    journal = [
        entry("start", "open", 0, credits(20_000, START, TILL), *goods("plate", 30, 9_000, "aurora")),
        entry("joins", "gain", 1, credits(50_000, "equity:contributed", TILL), credits(HAULER, "equity:contributed", f"asset:plant {ship} item=hauler"),
              units("hauler", 1, "in:given place=foundry", f"held:service {ship}"), party="pilot-1"),
        entry("sale-1", "sell", 2, *sold(10, 1_000, PLATE), place="aurora", party="lantern-works", actor="pilot-2"),
        entry("sale-2", "sell", 2, *sold(20, 1_200, PLATE), place="aurora", party="vega", actor="pilot-2"),
        entry("pocket", "move", 3, credits(4_000, TILL, "asset:cash place=wallet:pilot-1"), actor="pilot-1"),
        entry("pay-2", "spend", 4, credits(2_000, TILL, "expense:labor"), credits(1_000, "liability:payable lot=pay-2", "expense:labor"),
              party="pilot-2", actor="pilot-1"),
        entry("share-1", "pay", 5, credits(5_000, TILL, "equity:distributed"), party="pilot-1", actor="pilot-1"),
        entry("loan-2", "pay", 6, credits(1_500, TILL, "asset:lent"), lot="loan-2", party="pilot-2", actor="pilot-1"),
        works("day-6", 6, "pilot-1", "ship:hauler-1", work=10),
        entry("count-1", "count", 7, *seen(91_500, "treasury"), *seen(4_000, "wallet:pilot-1"), *seen(0, "aurora", "plate"))]
    expect = {
        "status": "sound", "result": {"net": 34_000 - 9_000 - 3_000}, "performance/sales": {"amount": 34_000, "related": 10_000},
        "performance/labor": {"amount": 3_000, "related": 3_000}, "position/loans": {"related": 1_500}, "position/payables": {"related": 1_000},
        "members/pilot-1": {"paidIn": 120_000, "takenOut": 5_000, "paidForWork": 0, "owed": 0, "holds": 4_000, "worked": 10 * HOUR},
        "members/pilot-2": {"paidIn": 0, "takenOut": 0, "paidForWork": 3_000, "owed": 1_000 - 1_500, "holds": None, "worked": 0},
        "equity/opening": {"amount": 29_000}, "equity/contributed": {"amount": 120_000}, "equity/distributed": {"amount": -5_000},
        "equity/closing": {"amount": 29_000 + 120_000 - 5_000 + 22_000},
        "liquidity": {"opening": 20_000, "operating": 32_000, "investing": -1_500, "financing": 45_000, "closing": 95_500},
        "parties/lantern-works": {"kind": "related", "revenue": 10_000}, "notes/related": {"amount": 10_000}, "notes/buyers": {"names": ["vega"]}, "questions/0": None}
    return journal, {"": (policy(7, parties={**PARTIES, "lantern-works": "related"}), expect)}


@case
def capital():
    fund, hall = "asset:restricted place=treasury lot=hall-fund", "place=aurora lot=hall-1 item=hall"
    owner = "holder:register lot=series-1 party={0}".format
    shares = lambda amount, source, target: move(amount, "share:lantern-a", source, target)
    issued = lambda amount, party: shares(amount, "holder:outstanding lot=series-1", owner(party))
    journal = [
        entry("start", "open", 0, credits(101_000, START, TILL), *asset("smelter", "smelter-1", SMELTER), issued(600, "pilot-1"), issued(400, "vega")),
        entry("raise", "gain", 2, credits(75_000, "equity:contributed", f"{fund} party=-"), issued(500, "kestrel"), party="kestrel", actor="pilot-1"),
        entry("hall-1-start", "begin", 4, opens("build", "hall-1"), credits(30_000, f"{fund} party=-", f"asset:plant:building {hall}"),
              place="aurora", lot="hall-1", actor="pilot-1"),
        entry("loan-1", "pay", 5, credits(50_000, "liability:borrowed", TILL), due("loan-1", "vega", 30), lot="loan-1", party="vega", actor="pilot-1"),
        entry("swap", "post", 8, shares(100, owner("vega"), owner("pilot-1"))),
        entry("interest-1", "spend", 10, credits(1_000, "liability:interest", "expense:interest"), lot="loan-1", party="vega"),
        entry("count-1", "count", 10, *seen(151_000, "treasury"))]
    expect = {
        "status": "sound", "result": {"net": -1_000}, "result/groups/finance": {"amount": -1_000}, "equity/closing": {"amount": 301_000 + 75_000 - 1_000},
        "liquidity": {"financing": 125_000, "investing": -30_000, "closing": 196_000, "free": 151_000, "restricted": 45_000},
        "position/borrowings": {"closing": 50_000}, "position/interest-due": {"closing": 1_000}, "position/plant": {"closing": 230_000},
        "funds/treasury|hall-fund": {"opening": 0, "received": 75_000, "paid": 30_000, "closing": 45_000},
        "instruments/share:lantern-a": {"opening": 1_000, "issued": 500, "transferred": 100, "closing": 1_500, "outstanding": 1_500, "holders": 3},
        "outsiders": {"netAssets": 375_000, "shares": 1_500, "held": 500 + 300, "amount": 200_000},
        "open/owed-by-us|borrowings|liability:borrowed|loan-1": {"amount": 50_000, "dueMs": 30 * DAY, "late": 0},
        "jobs/hall-1": {"kind": "build", "cost": 30_000}, "questions/0": None}
    return journal, {"": (policy(10), expect)}


@case
def old_stock():
    lamps = lambda amount, source, target: (units("lamp", amount, source, target), move(amount, "unpriced:lamp", source, target))
    journal = [
        entry("start", "open", 0, credits(10_000, START, TILL), *goods("plate", 100, 30_000, "aurora", basis="estimated"),
              *lamps(5, "in:opening place=aurora", "held:free place=aurora")),
        entry("relics", "gain", 2, units("relic", 10, "in:looted", "held:free"), place="aurora", actor="pilot-1"),
        entry("lamp-sale", "sell", 3, credits(4_000, "revenue:goods item=lamp", TILL), *lamps(2, "held:free", "out:sold"), place="aurora", party="vega", actor="pilot-2"),
        entry("relic-sale", "sell", 4, credits(2_000, "revenue:goods item=relic", TILL), units("relic", 4, "held:free", "out:sold"),
              place="aurora", party="vega", actor="pilot-2"),
        entry("count-1", "count", 7, *seen(16_000, "treasury"), *seen(100, "aurora", "plate"), *seen(3, "aurora", "lamp"), *seen(6, "aurora", "relic"))]
    expect = {
        "status": "sound", "result": {"net": 6_000}, "position/stock": {"closing": 30_000},
        "resources/plate|aurora": {"closing": 100, "cost": {"closing": 30_000}}, "resources/lamp|aurora": {"closing": 3, "unpriced": 3, "cost": {"closing": 0}},
        "resources/relic|aurora": {"in": {"looted": 10}, "out": {"sold": 4}, "closing": 6, "cost": {"closing": 0}},
        "notes/estimates": {"amount": 30_000, "names": ["start"]},
        "questions/0": {"kind": "unpriced", "item": "lamp", "amount": 3, "worth": None, "names": ["aurora"]}, "questions/1": None}
    return journal, {"": (policy(7), expect)}


@case
def ships():
    berth = lambda place, number: f"place={place} lot=ship:hauler-{number}"
    plant = lambda place, number: f"asset:plant {berth(place, number)} item=hauler"
    service = lambda place, number: f"held:service {berth(place, number)}"
    journal = [
        entry("start", "open", 0, credits(100_000, START, TILL), *(part for number in (1, 2, 4) for part in asset("hauler", f"ship:hauler-{number}", HAULER))),
        entry("moved-2", "move", 1, credits(HAULER, plant("foundry", 2), plant("aurora", 2)), units("hauler", 1, service("foundry", 2), service("aurora", 2)), actor="pilot-2"),
        entry("sold-4", "sell", 2, credits(HAULER, plant("foundry", 4), TILL), credits(10_000, "revenue:gain item=hauler", TILL),
              units("hauler", 1, service("foundry", 4), "out:sold"), place="foundry", party="kestrel", actor="pilot-2"),
        works("day-3", 3, "pilot-1", "ship:hauler-1", work=24, travel=8),
        works("day-6", 6, "pilot-2", "ship:hauler-1", work=8, wait=6, idle=2),
        works("day-8", 8, "pilot-3", idle=5),
        entry("hauler-3", "buy", 9, credits(HAULER, TILL, plant("foundry", 3)), units("hauler", 1, "in:bought", service("foundry", 3)),
              place="foundry", party="kestrel", actor="pilot-1"),
        entry("seen-3", "count", 9.5, *seen(1, "foundry", "hauler", lot="ship:hauler-3")),
        entry("moved-3", "move", 9.8, credits(HAULER, plant("foundry", 3), plant("aurora", 3)), units("hauler", 1, service("foundry", 3), service("aurora", 3)), actor="pilot-1"),
        entry("count-1", "count", 10, *seen(110_000, "treasury"))]
    expect = {
        "status": "sound", "result": {"net": 10_000, "once": 10_000}, "performance/disposal-gains": {"amount": 10_000},
        "liquidity": {"investing": 80_000 - 70_000}, "position/plant": {"closing": 3 * HAULER},
        "hours/ship:hauler-1": {"working": 32 * HOUR, "travelling": 8 * HOUR, "waiting": 6 * HOUR, "idle": 2 * HOUR, "recorded": 48 * HOUR,
                                "owned": 240 * HOUR, "notRecorded": 192 * HOUR, "pilots": ["pilot-1", "pilot-2"]},
        "hours/ship:hauler-2": {"place": "aurora", "recorded": 0, "owned": 240 * HOUR, "lastMs": DAY},
        "hours/ship:hauler-3": {"place": "aurora", "owned": 24 * HOUR}, "hours/ship:hauler-4": {"owned": 48 * HOUR}, "hours/pilot-3": {"idle": 5 * HOUR},
        "resources/hauler|foundry": {"closing": 1, "out": {"sold": 1}, "moved": -2}, "resources/hauler|aurora": {"closing": 2, "moved": 2},
        "counts/equipment|hauler|aurora|ship:hauler-3": {"books": 1, "counted": 1, "state": "agrees"}, "trust/counted/equipment": {"books": HAULER, "counted": HAULER},
        "questions/0": {"kind": "unseen", "lot": "ship:hauler-2", "worth": HAULER, "sinceMs": DAY, "whom": ["pilot-2"]}, "questions/1": None}
    return journal, {"": (policy(10), expect)}


@case
def one_pilot():
    wallet, me = "asset:cash place=wallet:pilot-2", {"entity": "pilot-2"}
    job = {"purpose": "sell-plates", "actor": "pilot-2", **me}
    journal = [
        entry("start", "open", 0, credits(90_000, START, wallet), *asset("hauler", "ship:hauler-1", HAULER), **me),
        entry("plates-1", "buy", 1, *bought("plate", 100, 60_000, wallet), place="foundry", party="kestrel", **job),
        entry("trip-1-fuel", "spend", 1, credits(20_000, wallet, "asset:wip:fuel lot=trip-1"), place="foundry", party="kestrel", **job),
        entry("trip-1-hours", "work", 3, move(40 * HOUR, "ms", "time:available", "time:work lot=ship:hauler-1"), **job),
        entry("trip-1-land", "yield", 3, credits(60_000, "asset:stock place=foundry item=plate", "asset:stock item=plate"),
              credits(20_000, "asset:wip:fuel place=foundry lot=trip-1", "asset:stock item=plate"),
              units("plate", 100, "held:free place=foundry", "held:free"), place="aurora", **job),
        entry("sale-1", "sell", 3, *sold(100, 1_200, 800, wallet), move(100, "metric:plates-sold", "outcome:measured", "outcome:achieved"),
              place="aurora", party="vega", **job),
        entry("count-1", "count", 7, *seen(130_000, "wallet:pilot-2"), *seen(0, "aurora", "plate"), *seen(0, "foundry", "plate"), **me)]
    expect = {
        "status": "sound", "entity": "pilot-2", "result": {"net": 120_000 - 60_000 - 20_000}, "equity/closing": {"amount": 200_000},
        "performance/sales": {"amount": 120_000}, "performance/cost-of-sales": {"amount": 80_000},
        "liquidity": {"opening": 90_000, "closing": 130_000, "lowest": {"amount": 10_000, "atMs": DAY}},
        "hours/ship:hauler-1": {"working": 40 * HOUR}, "purposes/sell-plates": {"revenue": 120_000, "cost": 80_000, "net": 40_000},
        "outcomes/sell-plates|plates-sold": {"goal": 100, "achieved": 100, "state": "reached", "cost": 80_000},
        "resources/plate|foundry": {"in": {"bought": 100}, "moved": -100, "closing": 0},
        "resources/plate|aurora": {"moved": 100, "out": {"sold": 100}, "closing": 0}, "questions/0": None}
    goal = {"id": "sell-plates", "parent": None, "title": "Sell plates at Aurora", "level": "standing", "aim": "earn",
            "goals": [{"metric": "plates-sold", "amount": "100"}], "revisions": []}
    parties = {"pilot-2": "self", "vega": "independent", "kestrel": "independent"}
    return journal, {"": (policy(7, parties=parties, purposes=[goal], **me), expect)}


def plates():
    weeks = [json.loads((HERE.parent / "plates" / f"week-{week}.policy.json").read_text()) for week in (1, 2)]
    expect = {
        "status": "sound", "trust": {"gaps": 0, "received": 240_000, "paid": 60_000 + 20_000 + 40_000 + 70_000, "share": 0},
        "result": {"net": 120_000, "once": 0, "prior": {"then": {"net": 70_000}, "now": {"net": 70_000}}},
        "performance/sales": {"amount": 200 * 1_200, "prior": {"then": 120_000}},
        "performance/cost-of-sales": {"amount": 60_000 + 20_000 + 40_000, "prior": {"then": 50_000}},
        "liquidity": {"opening": 200_000, "operating": 120_000, "investing": -70_000, "closing": 250_000, "lowest": {"amount": 80_000}},
        "position/plant": {"opening": 410_000, "closing": 480_000}, "equity/opening": {"amount": 540_000 + 70_000}, "equity/closing": {"amount": 730_000}}
    return {**weeks[1], "prior": weeks[0]["period"]}, expect


def texts():
    yield "plates/policy.json", json.dumps(plates()[0], indent=1) + "\n"
    yield "plates/expect.json", json.dumps({"policy.json": {"values": plates()[1]}}, indent=1) + "\n"
    for name, write in CASES.items():
        journal, closes = write()
        yield f"{name}/journal.ndjson", "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in journal)
        expected = {}
        for key, (rules, values, *after) in closes.items():
            file = f"{key}.policy.json" if key else "policy.json"
            expected[file] = {**({"after": f"{after[0]}.policy.json"} if after else {}), "values": values}
            yield f"{name}/{file}", json.dumps(rules, indent=1) + "\n"
        yield f"{name}/expect.json", json.dumps(expected, indent=1) + "\n"


if __name__ == "__main__":
    for path, text in texts():
        file = HERE / path
        file.parent.mkdir(exist_ok=True)
        file.write_text(text)
