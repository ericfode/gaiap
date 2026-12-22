"""Write the invented events, policies, booked journals and flow reports that docs/flows.md explains: world.py PROGRAM."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOUR = 3_600_000
CASH = {"as": "cash", "place": "treasury"}
MISSING = object()


def text(value):
    return None if value is None else str(int(value))


def cr(credits):
    return None if credits is None else credits * 100


def dims(words):
    return dict(word.split("=") for word in words.split())


def goods(item, units, amount=MISSING, **rest):
    return {"item": item, "units": text(units), **({} if amount is MISSING else {"amount": text(cr(amount))}), **rest}


def money(word, amount, **rest):
    return {"as": word, "amount": text(cr(amount)), **rest}


def cash(amount):
    return {**CASH, "amount": text(cr(amount))}


def cost(lot, word, amount=None):
    return {"to": lot, "as": word, **({} if amount is None else {"amount": text(cr(amount))})}


def spot(place):
    return {"place": place}


class Books:
    def __init__(self):
        self.rows = []

    def add(self, name, hour, kind, at, data, known=None, corrects=None, evidence=True, receipt=None):
        ms = None if hour is None else int(hour * HOUR)
        seen = ms if known is None else int(known * HOUR)
        earlier = next((row for row in self.rows if row["id"] == corrects), {"revision": 0})
        self.rows.append({
            "format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind,
            "effectiveMs": text(ms), "observedMs": text(seen), "admittedMs": text(seen), "revision": earlier["revision"] + 1,
            "corrects": corrects, "evidence": [receipt or f"receipt-{name}"] if evidence else [], "at": dims(at), "data": data})

    def work(self, name, hour, at, activity, hours, tokens=0, **rest):
        spent = [{"unit": "tokens", "amount": str(tokens)}] if tokens else []
        self.add(name, hour, "work", at, {"time": [{"as": activity, "amount": text(hours * HOUR)}], **({"spent": spent} if spent else {})}, **rest)

    def text(self):
        return "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in self.rows)


def purpose(name, parent=None, aim="make", level="standing", title=None, goals=(), revisions=()):
    return {"id": name, "parent": parent, "title": title or name.replace("-", " ").capitalize(), "level": level, "aim": aim,
            "goals": [{"metric": metric, "amount": str(amount)} for metric, amount in goals],
            "revisions": [{"revision": at + 1, "effectiveMs": text(start * HOUR), "admittedMs": text((known or start) * HOUR), "status": status,
                           "officer": (*officer, "steward")[0], "authority": f"vote-{at + 1}", "ceiling": text(ceiling)}
                          for at, (start, known, status, ceiling, *officer) in enumerate(revisions)]}


def policy(purposes, start=0, stop=168, known=None, uses=(), quotes=(), parties=(), hourly=None):
    return {"format": "gaiap-policy/1", "entity": "lantern",
            "period": {"fromMs": text(start * HOUR), "toMs": text(stop * HOUR), "knownByMs": text((known or stop) * HOUR)},
            "prior": None, "pools": "place", "materiality": "0", **({"limits": {"perHour": text(hourly)}} if hourly else {}), "purposes": purposes,
            "places": [{"id": name, "parent": None, "kind": kind} for name, kind in
                       (("quarry", "mine"), ("foundry", "refinery"), ("aurora", "station"), ("borealis", "station"), ("treasury", "account"))],
            "parties": [{"id": name, "kind": "independent"} for name in ("vega", "kestrel", "guest", "insurer")] + [{"id": name, "kind": kind} for name, kind in parties],
            "uses": [{"item": item, "place": place, "designation": what} for item, place, what in uses],
            "quotes": [{"item": item, "place": place, "side": side, "price": str(price), "depth": text(depth), "atMs": text(hour * HOUR)}
                       for item, place, side, price, depth, hour in quotes],
            "baseline": None, "public": None}


def plates():
    books = Books()
    mine, haul, make, sell = "place=quarry purpose=mine-ore", "purpose=haul-ore", "place=foundry purpose=make-plates", "place=aurora purpose=sell-plates"
    books.add("open", 0, "open", "", {"balances": [cash(100000)]})
    books.add("buy-fuel", 2, "buy", f"{mine} actor=pilot-1 party=vega", {"goods": [goods("fuel", 120, 2400)], "by": [CASH]})
    books.add("mine-start", 2, "begin", f"{mine} lot=run-1 actor=pilot-1", {"as": "run"})
    books.add("mine-fuel", 2, "use", f"{mine} lot=run-1 actor=pilot-1", {"goods": [goods("fuel", 100)], "from": spot("quarry"), "into": [cost("run-1", "fuel")]})
    books.work("mine-hours", 6, f"{mine} lot=run-1 actor=pilot-1", "work", 4, 40000)
    books.add("mine-pay", 6, "spend", f"{mine} lot=run-1 actor=pilot-1", {"by": [cash(1000)], "into": [cost("run-1", "labor")]})
    books.add("mine-land", 6, "yield", f"{mine} lot=run-1 actor=pilot-1", {"goods": [goods("ore", 400)], "final": True, "to": spot("quarry")})
    books.add("haul-start", 7, "begin", f"{haul} lot=run-2 actor=pilot-2", {"as": "run", "goods": [goods("ore", 400)], "from": spot("quarry")})
    books.add("haul-fuel", 7, "use", f"{haul} lot=run-2 actor=pilot-2", {"goods": [goods("fuel", 10)], "from": spot("quarry"), "into": [cost("run-2", "fuel")]})
    books.work("haul-hours", 10, f"{haul} lot=run-2 actor=pilot-2", "travel", 3, 20000)
    books.add("haul-land", 10, "yield", f"{haul} lot=run-2 actor=pilot-2", {"how": "landed", "goods": [goods("ore", 400)], "final": True, "to": spot("foundry")})
    books.add("make-start", 12, "begin", f"{make} lot=plates-7 actor=pilot-3", {"as": "job", "goods": [goods("ore", 400)], "from": spot("foundry")})
    books.add("make-fee", 12, "spend", f"{make} lot=plates-7 actor=pilot-3 party=kestrel", {"by": [cash(800)], "into": [cost("plates-7", "fee")]})
    books.work("make-hours", 13, f"{make} lot=plates-7 actor=pilot-3", "work", 1, 10000)
    books.add("make-done", 14, "yield", f"{make} lot=plates-7 actor=pilot-3", {"used": [goods("ore", 400)], "goods": [goods("plates", 40)], "final": True})
    books.work("carry-hours", 18, "purpose=sell-plates actor=pilot-2", "travel", 1, 8000)
    books.add("carry", 18, "move", "purpose=sell-plates actor=pilot-2", {"goods": [goods("plates", 40)], "from": spot("foundry"), "to": spot("aurora")})
    books.add("sell", 20, "sell", f"{sell} actor=pilot-2 party=vega", {"goods": [goods("plates", 25, 4500)], "charges": [money("fee", 90)], "by": [CASH]})
    books.work("sell-hours", 20, f"{sell} actor=pilot-2", "work", 0.5, 4000)
    books.add("raid", 30, "lose", f"{sell} actor=pilot-2", {"cause": "piracy", "goods": [goods("plates", 5)]})
    books.add("sold", 30, "achieve", f"{sell} actor=pilot-2", {"results": [{"metric": "plates-delivered", "amount": "25"}]})
    return books, {"plates": policy([
        purpose("plates", None, "earn", "initiative", "Plates from our own ore"), purpose("mine-ore", "plates"), purpose("haul-ore", "plates", "move"),
        purpose("make-plates", "plates"), purpose("sell-plates", "plates", "earn", goals=[("plates-delivered", 30)])], stop=48, uses=[("fuel", None, "supply")])}


def fuel():
    books = Books()
    store, ore, smelt, far = "place=aurora purpose=fuel-store", "place=quarry purpose=ore-run", "place=foundry purpose=smelting", "place=aurora purpose=far-run"
    books.add("open", 0, "open", "", {"balances": [cash(50000)], "plant": [{"lot": "ship-2", "item": "hauler", "place": "aurora", "amount": text(cr(3000))}]})
    books.add("fuel-day-1", 5, "buy", f"{store} actor=pilot-1 party=kestrel", {"goods": [goods("fuel", 100, 1000)], "by": [CASH]})
    books.add("fuel-day-2", 30, "buy", f"{store} actor=pilot-1 party=vega", {"goods": [goods("fuel", 300, 4200)], "by": [CASH]})
    books.add("ore-start", 32, "begin", f"{ore} lot=run-1 actor=pilot-1", {"as": "run", "with": "ship-2"})
    books.add("ore-fuel", 32, "use", f"{ore} lot=run-1 actor=pilot-1", {"goods": [goods("fuel", 100)], "from": spot("aurora"), "into": [cost("run-1", "fuel")]})
    books.add("ore-land", 40, "yield", f"{ore} lot=run-1 actor=pilot-1", {"goods": [goods("ore", 50)], "final": True, "to": spot("aurora")})
    books.add("ore-sold", 45, "sell", "place=aurora purpose=ore-run actor=pilot-1 party=vega", {"goods": [goods("ore", 30, 1800)], "by": [CASH]})
    books.add("smelt-start", 50, "begin", f"{smelt} lot=smelt-1 actor=pilot-3", {"as": "job"})
    books.add("smelt-fuel", 50, "use", f"{smelt} lot=smelt-1 actor=pilot-3", {"goods": [goods("fuel", 60)], "from": spot("aurora"), "into": [cost("smelt-1", "fuel")]})
    books.add("far-start", 60, "begin", f"{far} lot=run-2 actor=pilot-2", {"as": "run", "with": "ship-2"})
    books.add("far-fuel", 60, "use", f"{far} lot=run-2 actor=pilot-2", {"goods": [goods("fuel", 200)], "from": spot("aurora"), "into": [cost("run-2", "fuel")]})
    books.add("ship-lost", 70, "lose", f"{far} actor=pilot-2", {"cause": "storm", "plant": [{"lot": "ship-2"}]})
    books.add("run-lost", 70, "close", f"{far} lot=run-2 actor=pilot-2", {"into": [{"as": "loss:storm"}]})
    return books, {"fuel": policy([
        purpose("fuel-store", None, "support", title="Fuel store at Aurora"), purpose("ore-run", None, "earn"),
        purpose("smelting", None, "make", "order", goals=[("bars", 30)]), purpose("far-run", None, "explore")], uses=[("fuel", "aurora", "supply")])}


def weeks():
    books = Books()
    water, oxygen, plate, scrap = (f"place={place} purpose={name}" for place, name in
                                   (("aurora", "guest-water"), ("aurora", "guest-water"), ("foundry", "plate-trade"), ("borealis", "scrap-trade")))
    north = "place=borealis purpose=guest-water"

    def trade(name, hour, at, item, units, paid, earned):
        books.add(f"{name}-in", hour, "buy", f"{at} party=vega", {"goods": [goods(item, units, paid)], "by": [CASH]})
        books.add(f"{name}-out", hour + 20, "sell", f"{at} party=guest", {"goods": [goods(item, units, earned)], "by": [CASH]})

    books.add("open", 0, "open", "", {"balances": [cash(50000)]})
    trade("w1-water", 10, water, "water", 100, 2000, 5000)
    trade("w1-north", 12, north, "water", 50, 1000, 4000)
    trade("w1-air", 14, oxygen, "oxygen", 40, 240, 400)
    trade("w1-scrap", 16, scrap, "scrap", 10, 100, 250)
    books.add("w1-rent", 100, "spend", f"{water} party=kestrel", {"by": [cash(300)], "into": [{"as": "other:rent"}]})
    books.work("w1-hours", 100, f"{water} actor=pilot-1", "work", 10)
    books.add("w1-guests", 150, "achieve", f"{water} actor=pilot-1", {"results": [{"metric": "guests", "amount": "15"}]})
    books.add("w1-late", 160, "spend", f"{water} party=kestrel", {"by": [cash(120)], "into": [{"as": "upkeep"}]}, known=200)
    trade("w2-water", 178, water, "water", 120, 2640, 6600)
    trade("w2-north", 180, north, "water", 90, 1800, 7200)
    trade("w2-air", 182, oxygen, "oxygen", 80, 480, 800)
    trade("w2-plates", 184, plate, "plates", 10, 1000, 1300)
    trade("w2-ice", 186, water, "ice", 10, 50, 80)
    books.add("w2-rent", 268, "spend", f"{water} party=kestrel", {"by": [cash(350)], "into": [{"as": "other:rent"}]})
    books.work("w2-hours", 268, f"{water} actor=pilot-1", "work", 12)
    books.add("w2-guests", 318, "achieve", f"{water} actor=pilot-1", {"results": [{"metric": "guests", "amount": "21"}]})
    purposes = [purpose("trading", None, "earn", "initiative", "Everything Lantern sells"), purpose("guest-water", "trading", "earn", title="Water and air for guests"),
                purpose("plate-trade", "trading", "earn"), purpose("scrap-trade", "trading", "earn")]
    return books, {"week-1": policy(purposes), "week-1-again": policy(purposes, known=336), "week-2": policy(purposes, 168, 336)}


def week(right):
    books = Books()

    def spend(name, hour, where, amount, word, party="kestrel", **rest):
        books.add(name, hour, "spend", f"{where} party={party}", {"by": [cash(amount)], "into": [{"as": word}]}, **rest)

    def buy(name, hour, where, item, units, paid, party="vega"):
        books.add(name, hour, "buy", f"{where} party={party}", {"goods": [goods(item, units, paid)], "by": [CASH]})

    def sell(name, hour, where, item, units, earned, party="vega", sure=True, **rest):
        books.add(name, hour, "sell", f"{where} party={party}", {"goods": [goods(item, units, earned)], "by": [CASH], **({} if sure else {"basis": "uncertain"})}, **rest)

    def reach(name, hour, where, metric, amount, **rest):
        books.add(name, hour, "achieve", where, {"results": [{"metric": metric, "amount": str(amount)}]}, **rest)

    def place(name, where="aurora"):
        return f"place={where} purpose={name}"

    haulers = [{"lot": lot, "item": "hauler", "place": "aurora", "amount": text(cr(credits))} for lot, credits in (("ship-1", 1200), ("ship-2", 900))]
    books.add("open", 0, "open", "", {"balances": [cash(100000)], "plant": haulers})

    border = place("border-run", "borealis")
    buy("plates", 5, border, "plates", 50, 5000)
    books.work("border-hours", 50, f"{border} actor=pilot-1", "work", 28)
    books.work("border-rest", 52, "place=borealis actor=pilot-1", "idle", 2)
    if not right:
        books.add("raid", 20, "lose", f"{border} actor=pilot-1", {"cause": "piracy", "goods": [goods("plates", 40)]})
        books.add("claim", 21, "begin", f"{border} lot=claim-9 party=insurer", {"as": "claim", "claimed": text(cr(4000))})
        books.add("claim-paid", 40, "collect", f"{border} lot=claim-9 party=insurer", {"from": [money("recovery", 1500)], "to": [cash(1500)]})
    sell("plates-sold", 60, border, "plates", 50 if right else 10, 8000 if right else 1600, "kestrel")

    water = place("guest-water")
    buy("water", 30, water, "water", 100, 2000)
    sell("water-1", 50, water, "water", 40, 1600, "guest")
    sell("water-2", 120, water, "water", 20, 800, "guest")
    books.add("water-count", 150, "count", water, {"goods": [goods("water", 40 if right else 33)]})
    books.work("water-hours", 100, f"{water} actor=pilot-7", "work", 36 if right else 12)
    books.work("water-idle", 130, "place=aurora actor=pilot-7", "idle", 4 if right else 28)

    upkeep = place("station-upkeep")
    books.add("bill", 60, "spend", f"{upkeep} party=kestrel", {"by": [money("payable", 640, lot="bill-9", dueMs=text(100 * HOUR))], "into": [{"as": "upkeep"}]})
    if right:
        books.add("bill-paid", 98, "pay", f"{upkeep} party=kestrel", {"from": [cash(640)], "to": [money("payable", 640, lot="bill-9")]})
    spend("patch", 130 if right else None, upkeep, 55, "upkeep", known=140)
    spend("stray", 44, upkeep if right else "place=aurora", 260, "other")
    books.work("stray-hours", 90, f"{upkeep if right else 'place=aurora'} actor=pilot-9", "work", 10)
    reach("station-open", 166, upkeep, "station-days", 7)
    if not right:
        books.add("till-short", 160, "gap", "place=aurora", {"how": "missing", "cash": [{"place": "treasury", "amount": text(cr(300))}]})
        books.add("ore-found", 160, "gap", "place=quarry", {"how": "found", "goods": [goods("ore", 5)]})

    cold = place("cold-store")
    buy("coolant", 8, cold, "coolant", 500, 2500)
    if right:
        books.add("coolant-used", 110, "use", cold, {"goods": [goods("coolant", 200)], "into": [{"as": "supplies"}]})
    reach("cold-days", 166, cold, "cold-days", 7)

    smelt = place("smelting", "foundry")
    buy("iron", 9, smelt, "iron", 90, 900)
    books.add("smelt-start", 10, "begin", f"{smelt} lot=smelt-1", {"as": "job", "goods": [goods("iron", 90)], "from": spot("foundry")})
    if right:
        books.add("smelt-done", 14, "yield", f"{smelt} lot=smelt-1", {"used": [goods("iron", 90)], "goods": [goods("bars", 30)], "final": True})
        sell("bars-sold", 100, smelt, "bars", 30, 1500)

    post = place("crate-post")
    buy("crates", 11, post, "crates", 10, 400)
    books.add("crates-sent", 12, "begin", f"{post} lot=parcel-3 party=kestrel", {"as": "parcel", "goods": [goods("crates", 10)], "from": spot("aurora"), "dueMs": text(60 * HOUR)})
    if right:
        books.add("crates-landed", 50, "yield", f"{post} lot=parcel-3 party=kestrel", {"how": "landed", "goods": [goods("crates", 10)], "to": spot("borealis"), "final": True})
        sell("crates-sold", 100, place("crate-post", "borealis"), "crates", 10, 700)

    berth = f"{place('berth-service')} lot=inv-4 party=vega"
    books.add("berths", 20, "earn", berth, {"services": [money("berth", 1200)], "by": [money("receivable", 1200, lot="inv-4", dueMs=text(72 * HOUR))]})
    if right:
        books.add("berths-paid", 70, "collect", berth, {"from": [money("receivable", 1200, lot="inv-4")], "to": [cash(1200)]})

    far = place("far-run")
    buy("spice", 11, far, "spice", 10, 200)
    buy("fuel", 11, far, "fuel", 90, 900)
    books.add("far-start", 12, "begin", f"{far} lot=run-4", {"as": "run", "goods": [goods("spice", 10)], "from": spot("aurora"), "with": "ship-1"})
    books.add("far-fuel", 12, "use", f"{far} lot=run-4", {"goods": [goods("fuel", 90)], "from": spot("aurora"), "into": [cost("run-4", "fuel")]})
    books.add("far-land", 18, "yield", f"{far} lot=run-4", {"how": "landed", "goods": [goods("spice", 10)], "to": spot("borealis"), "final": True})
    sell("spice-sold", 19, place("far-run", "borealis"), "spice", 10, 1500 if right else 500)

    guests = place("guest-berths")
    spend("rent", 25, guests, 800, "other:rent")
    books.add("guest-nights", 90, "earn", f"{guests} party=guest", {"services": [money("berth", 1000 if right else 300)], "by": [CASH]})

    ice = place("ice-sales")
    if right:
        buy("ice", 26, ice, "ice", 50, 350)
    else:
        books.add("ice", 26, "gain", ice, {"how": "salvaged", "goods": [goods("ice", 50, None)]})
    sell("ice-sold", 27, ice, "ice", 50, 700, "guest")

    survey = place("survey")
    spend("charts", 15, survey, 450, "other:charts")
    gate = place("guard-gate", "borealis")
    reach("watches", 100, gate, "watches", 5 if right else 3)
    ferry = place("ferry")
    spend("ferry-fuel", 24, ferry, 150, "fuel")
    books.add("ferry-start", 125, "begin", f"{ferry} lot=run-7", {"as": "run", "with": "ship-1"})
    books.add("ferry-end", 130, "close", f"{ferry} lot=run-7", {})
    reach("ferried", 130, ferry, "passengers", 20 if right else 12)
    if right:
        books.add("survey-start", 90, "begin", f"{survey} lot=run-8", {"as": "run", "with": "ship-2"})
        books.add("survey-end", 110, "close", f"{survey} lot=run-8", {})
        reach("mapped", 110, survey, "systems-mapped", 3)
    else:
        reach("watches-told", 101, gate, "watches", 2, evidence=False)

    panels, dock = place("panel-shop", "borealis"), place("dock")
    buy("panels", 30, panels, "panels", 10, 700)
    books.add("panels-carried", 35, "move", place("panel-shop"), {"goods": [goods("panels", 10)], "from": spot("borealis"), "to": spot("aurora")})
    sell("panels-sold", 40, place("panel-shop"), "panels", 10, 900)
    books.add("panels-promised", 41, "begin", f"{place('panel-shop')} lot=contract-5 party=vega", {"as": "contract", "promised": text(cr(450)), "dueMs": text((400 if right else 150) * HOUR)})
    where = "borealis" if right else "aurora"
    buy("dock-panels", 42, place("dock", where), "panels", 10, 700 if right else 1100, "kestrel")
    books.add("dock-start", 43, "begin", f"{dock} lot=dock-build", {"as": "build"})
    books.add("dock-frame", 43, "use", f"{dock} lot=dock-build", {"goods": [goods("panels", 10)], "from": spot(where), "into": [{"to": "dock-build"}]})
    books.add("dock-crew", 44, "spend", f"{dock} lot=dock-build party=kestrel", {"by": [cash(4000 if right else 4500)], "into": [{"to": "dock-build"}]})
    books.add("dock-done", 120, "yield", f"{dock} lot=dock-build", {"plant": [{"lot": "dock-1", "item": "dock"}], "final": True})
    reach("dock-open", 121, dock, "docks-open", 1)

    gears = place("gear-shop", "foundry")
    buy("blanks", 95, gears, "blanks", 8, 720 if right else 1040)
    books.add("gears-start", 96, "begin", f"{gears} lot=gears-1", {"as": "job", "goods": [goods("blanks", 8)], "from": spot("foundry")})
    books.add("gears-done", 100, "yield", f"{gears} lot=gears-1", {"used": [goods("blanks", 8)], "goods": [goods("gears", 8)], "final": True})
    sell("gears-sold", 110, gears, "gears", 8, 1600)

    salt = place("salt-run")
    buy("salt", 52, place("salt-run", "borealis"), "salt", 10, 100 if right else 300)
    buy("salt-fuel", 52, place("salt-run", "borealis"), "fuel", 10, 100)
    books.add("salt-start", 53, "begin", f"{salt} lot=run-6", {"as": "run", "goods": [goods("salt", 10)], "from": spot("borealis"), "with": "ship-1"})
    books.add("salt-burn", 53, "use", f"{salt} lot=run-6", {"goods": [goods("fuel", 10)], "from": spot("borealis"), "into": [cost("run-6", "fuel")]})
    books.add("salt-land", 55, "yield", f"{salt} lot=run-6", {"how": "landed", "goods": [goods("salt", 10)], "to": spot("aurora"), "final": True})
    sell("salt-sold", 57, salt, "salt", 10, 500)

    desk = place("courier-desk")
    books.work("desk-hours", 79, f"{desk} actor=pilot-4", "work", 3 if right else 30)
    books.add("letters", 80, "earn", f"{desk} party=guest", {"services": [money("courier", 300)], "by": [CASH]})

    shop = place("workshop")
    buy("resin", 31, shop, "resin", 100, 400)
    if not right:
        books.add("resin-spilt", 32, "use", shop, {"goods": [goods("resin", 20)], "into": [{"as": "waste"}]})
    books.add("resin-used", 101, "use", shop, {"goods": [goods("resin", 100 if right else 80)], "into": [{"as": "supplies"}]})
    reach("hulls", 102, shop, "hulls-mended", 2)

    pals, scrap, tools, snacks, maps = (place(name) for name in ("pal-trade", "scrap-sales", "tool-shop", "snack-bar", "map-sales"))
    buy("oxygen", 45, pals, "oxygen", 20, 100)
    sell("oxygen-sold", 46, pals, "oxygen", 20, 400, "kestrel" if right else "pal")
    buy("scrap", 45, scrap, "scrap", 10, 50)
    sell("scrap-sold", 46, scrap, "scrap", 10, 300, "kestrel" if right else "drifter")
    buy("tools", 45, tools, "tools", 5, 60)
    sell("tools-sold", 46, tools, "tools", 5, 200, "kestrel", evidence=right)
    buy("snacks", 45, snacks, "snacks", 10, 80)
    sell("snacks-1", 47, snacks, "snacks", 5, 100, "guest", receipt="receipt-till-1")
    sell("snacks-2", 48 if right else 47, snacks, "snacks", 5, 100, "guest", receipt="receipt-till-2" if right else "receipt-till-1")
    buy("map", 90, maps, "map", 1, 30)
    sell("map-sold", 91, maps, "map", 1, 90, "kestrel", sure=right)

    tea, lenses, pots, loans = place("tea-room"), place("lens-shop", "foundry"), place("pottery"), place("loan-desk")
    buy("tea", 45, tea, "tea", 20, 400)
    sell("tea-sold", 47, tea, "tea", 20, 500 if right else 300, "guest")
    books.add("tea-patron", 60, "collect", f"{tea} party=kestrel", {"from": [money("support", 150)], "to": [cash(150)]})
    buy("glass", 60, lenses, "glass", 40, 320)
    books.add("lens-start", 61, "begin", f"{lenses} lot=lens-1", {"as": "job", "goods": [goods("glass", 40)], "from": spot("foundry")})
    books.add("lens-fee", 61, "spend", f"{lenses} lot=lens-1 party=kestrel", {"by": [cash(80)], "into": [cost("lens-1", "fee")]})
    books.add("lens-done", 64, "yield", f"{lenses} lot=lens-1", {"used": [goods("glass", 40)], "goods": [goods("lenses", 4)], "final": True})
    sell("lenses-sold", 70, lenses, "lenses", 4, 600)
    buy("pots", 45, pots, "pots", 10, 300)
    sell("pots-sold", 48, pots, "pots", 10 if right else 5, 400 if right else 200, "guest")
    if not right:
        books.add("pots-gone", 50, "lose", place("guard-gate"), {"cause": "robbery", "goods": [goods("pots", 5)]})
    books.add("loan", 70, "pay", f"{loans} party={'vega' if right else 'pal'} lot=loan-2", {"from": [cash(200)], "to": [{"as": "lent", "dueMs": text(400 * HOUR)}]})
    books.add("loan-interest", 90, "earn", f"{loans} party=vega", {"services": [money("interest", 50)], "by": [CASH]})

    spend("plan-a", 50, place("wing-a"), 100, "fee")
    spend("plan-b", 51, place("wing-b"), 100, "fee", "kestrel" if right else "pilot-5")
    books.work("plan-hours", 50, f"{place('wing-b')} actor=pilot-5", "work", 4)
    reach("plan-a-drawn", 52, place("wing-a"), "plans", 1)
    reach("plan-b-drawn", 53, place("wing-b"), "plans", 1)
    spend("old-dock-bill", 45 if right else 90, place("old-dock"), 120, "upkeep")
    reach("old-dock-ships", 40, place("old-dock"), "ships-docked", 2)
    spend("outpost-bill", 35 if right else 60, place("outpost", "borealis"), 75, "upkeep")
    spend("new-wing-bill", 85 if right else 70, place("new-wing"), 90, "fee")
    reach("new-wing-rooms", 90, place("new-wing"), "rooms", 1)
    lease = place("old-lease")
    books.add("lease-bill", 20, "spend", f"{lease} party=kestrel", {"by": [money("payable", 330, lot="lease-1", dueMs=text(400 * HOUR))], "into": [{"as": "other:rent"}]})
    reach("lease-days", 48, lease, "lease-days", 2)
    if right:
        books.add("lease-paid", 55, "pay", f"{lease} party=kestrel", {"from": [cash(330)], "to": [money("payable", 330, lot="lease-1")]})

    active, earn = [(0, None, "active", cr(5000))], "earn"
    return books, policy([
        purpose("trading", None, earn, "initiative", "Everything Lantern sells"),
        *(purpose(name, "trading", earn) for name in ("border-run", "guest-water", "berth-service", "far-run", "guest-berths", "ice-sales", "panel-shop", "gear-shop",
                                                      "salt-run", "courier-desk", "pal-trade", "scrap-sales", "tool-shop", "snack-bar", "map-sales", "tea-room", "lens-shop", "pottery", "loan-desk")),
        purpose("smelting", "trading", earn, "order"), purpose("crate-post", "trading", earn, "order"),
        purpose("home", None, "support", "initiative", "Keeping Aurora open", [("station-days", 7)]),
        purpose("station-upkeep", "home", "support", goals=[("station-days", 7)]), purpose("cold-store", "home", "support", goals=[("cold-days", 7)]),
        purpose("workshop", "home", "make", goals=[("hulls-mended", 2)]), purpose("ferry", "home", "move", goals=[("passengers", 20)]),
        purpose("survey", None, "explore", goals=[("systems-mapped", 3)]), purpose("guard-gate", None, "defend", goals=[("watches", 5)]),
        purpose("dock", None, "build", "project", goals=[("docks-open", 1)], revisions=active),
        purpose("expansion", None, "build", "initiative", goals=[("plans", 2)], revisions=[(0, None, "active", cr(10000))]),
        purpose("wing-a", "expansion", "build", "project", goals=[("rooms", 4)], revisions=active),
        purpose("wing-b", "expansion", "build", "project", goals=[("rooms", 4)], revisions=[(0, None, "active", cr(4000 if right else 7000), "pilot-5")]),
        purpose("old-dock", None, "serve", "project", goals=[("ships-docked", 2)], revisions=[(0, None, "active", cr(1000)), (50, None, "closed", cr(1000))]),
        purpose("outpost", None, "defend", "project", goals=[("watch-days", 7)], revisions=[(0, None, "active", cr(1000)), (40, None, "paused", cr(1000))]),
        purpose("new-wing", None, "build", "project", goals=[("rooms", 2)], revisions=[(80, None, "active", cr(1000))]),
        purpose("old-lease", None, "support", "project", goals=[("lease-days", 2)], revisions=[(0, None, "active", cr(1000)), (60, None, "closed", cr(1000))])],
        quotes=[("gears", "foundry", "ask", cr(100), 50, 100), ("salt", "aurora", "ask", cr(25), 10, 55), ("oxygen", "aurora", "bid", cr(3), 100, 46), ("glass", "foundry", "bid", cr(5 if right else 20), 40, 60)], parties=[("pal", "related"), ("pilot-5", "member")], hourly=cr(20))


def leaks():
    books, rules = week(False)
    return books, {"leaks": rules}


def clean():
    books, rules = week(True)
    return books, {"clean": rules}


WORLD = {"plates": plates, "fuel": fuel, "weeks": weeks, "leaks": leaks, "clean": clean}


def printed(program, *args):
    run = subprocess.run([program, *map(str, args)], capture_output=True, text=True)
    if run.returncode:
        sys.exit(f"{args[1]}: {run.stderr.strip()}")
    return run.stdout


def main(program):
    for name, make in WORLD.items():
        books, rules = make()
        events, first = HERE / f"{name}.events.ndjson", HERE / f"{next(iter(rules))}.policy.json"
        events.write_text(books.text())
        for title, rule in rules.items():
            (HERE / f"{title}.policy.json").write_text(json.dumps(rule, indent=1) + "\n")
        (HERE / f"{name}.ndjson").write_text(printed(program, "book", events, first))
    report(program)


def report(program):
    flows = lambda books, rules, *asked: printed(program, "flows", HERE / f"{books}.ndjson", HERE / f"{rules}.policy.json", *asked)
    for name in ("plates", "fuel", "leaks"):
        (HERE / f"{name}.flows.json").write_text(flows(name, name))
    (HERE / "fuel.trace.json").write_text(flows("fuel", "fuel", "--trace", "fuel-day-2"))
    with tempfile.TemporaryDirectory() as folder:
        weeks = [Path(folder) / f"{name}.json" for name in ("week-1", "week-2")]
        for week in weeks:
            week.write_text(flows("weeks", week.stem))
        (HERE / "weeks.change.json").write_text(printed(program, "flows", "--compare", *weeks))


if __name__ == "__main__":
    main(sys.argv[1])
