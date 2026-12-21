"""Write the invented events, policies and booked journals that docs/flows.md explains: world.py PROGRAM."""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOUR = 3_600_000
CASH = {"as": "cash", "place": "treasury"}
MISSING = object()


def text(value):
    return None if value is None else str(int(value))


def dims(words):
    return dict(word.split("=") for word in words.split())


def goods(item, units, amount=MISSING, **rest):
    return {"item": item, "units": text(units), **({} if amount is MISSING else {"amount": text(amount)}), **rest}


def money(word, amount, **rest):
    return {"as": word, "amount": text(amount), **rest}


def cash(amount):
    return {**CASH, "amount": text(amount)}


def cost(lot, word, amount=None):
    return {"to": lot, "as": word, **({} if amount is None else {"amount": text(amount)})}


def spot(place):
    return {"place": place}


class Books:
    def __init__(self):
        self.rows = []

    def add(self, name, hour, kind, at, data, known=None, corrects=None, evidence=True):
        ms = int(hour * HOUR)
        seen = ms if known is None else int(known * HOUR)
        earlier = next((row for row in self.rows if row["id"] == corrects), {"revision": 0})
        self.rows.append({
            "format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind,
            "effectiveMs": str(ms), "observedMs": str(seen), "admittedMs": str(seen), "revision": earlier["revision"] + 1,
            "corrects": corrects, "evidence": [f"receipt-{name}"] if evidence else [], "at": dims(at), "data": data})

    def work(self, name, hour, at, activity, hours, tokens=0, **rest):
        spent = [{"unit": "tokens", "amount": str(tokens)}] if tokens else []
        self.add(name, hour, "work", at, {"time": [{"as": activity, "amount": text(hours * HOUR)}], **({"spent": spent} if spent else {})}, **rest)

    def text(self):
        return "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in self.rows)


def purpose(name, parent=None, aim="make", level="standing", title=None, goals=(), revisions=()):
    return {"id": name, "parent": parent, "title": title or name.replace("-", " ").capitalize(), "level": level, "aim": aim,
            "goals": [{"metric": metric, "amount": str(amount)} for metric, amount in goals],
            "revisions": [{"revision": at + 1, "effectiveMs": text(start * HOUR), "admittedMs": text((known or start) * HOUR), "status": status,
                           "officer": "steward", "authority": f"vote-{at + 1}", "ceiling": text(ceiling)}
                          for at, (start, known, status, ceiling) in enumerate(revisions)]}


def policy(purposes, start=0, stop=168, known=None, uses=(), quotes=()):
    return {"format": "gaiap-policy/1", "entity": "lantern",
            "period": {"fromMs": text(start * HOUR), "toMs": text(stop * HOUR), "knownByMs": text((known or stop) * HOUR)},
            "prior": None, "pools": "place", "materiality": "0", "purposes": purposes,
            "places": [{"id": name, "parent": None, "kind": kind} for name, kind in
                       (("quarry", "mine"), ("foundry", "refinery"), ("aurora", "station"), ("borealis", "station"), ("treasury", "account"))],
            "parties": [{"id": name, "kind": "independent"} for name in ("vega", "kestrel", "guest", "insurer")],
            "uses": [{"item": item, "place": place, "designation": what} for item, place, what in uses],
            "quotes": [{"item": item, "place": place, "side": side, "price": str(price), "depth": None, "atMs": text(hour * HOUR)}
                       for item, place, side, price, hour in quotes],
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
    books.work("haul-hours", 9, f"{haul} lot=run-2 actor=pilot-2", "travel", 2, 20000)
    books.add("haul-land", 9, "yield", f"{haul} lot=run-2 actor=pilot-2", {"how": "landed", "goods": [goods("ore", 400)], "final": True, "to": spot("foundry")})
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
    books.add("open", 0, "open", "", {"balances": [cash(50000)], "plant": [{"lot": "ship-2", "item": "hauler", "place": "aurora", "amount": "3000"}]})
    books.add("fuel-day-1", 5, "buy", f"{store} actor=pilot-1 party=kestrel", {"goods": [goods("fuel", 100, 1000)], "by": [CASH]})
    books.add("fuel-day-2", 30, "buy", f"{store} actor=pilot-1 party=vega", {"goods": [goods("fuel", 300, 4200)], "by": [CASH]})
    books.add("ore-start", 32, "begin", f"{ore} lot=run-1 actor=pilot-1", {"as": "run"})
    books.add("ore-fuel", 32, "use", f"{ore} lot=run-1 actor=pilot-1", {"goods": [goods("fuel", 100)], "from": spot("aurora"), "into": [cost("run-1", "fuel")]})
    books.add("ore-land", 40, "yield", f"{ore} lot=run-1 actor=pilot-1", {"goods": [goods("ore", 50)], "final": True, "to": spot("aurora")})
    books.add("ore-sold", 45, "sell", "place=aurora purpose=ore-run actor=pilot-1 party=vega", {"goods": [goods("ore", 30, 1800)], "by": [CASH]})
    books.add("smelt-start", 50, "begin", f"{smelt} lot=smelt-1 actor=pilot-3", {"as": "job"})
    books.add("smelt-fuel", 50, "use", f"{smelt} lot=smelt-1 actor=pilot-3", {"goods": [goods("fuel", 60)], "from": spot("aurora"), "into": [cost("smelt-1", "fuel")]})
    books.add("far-start", 60, "begin", f"{far} lot=run-2 actor=pilot-2", {"as": "run"})
    books.add("far-fuel", 60, "use", f"{far} lot=run-2 actor=pilot-2", {"goods": [goods("fuel", 200)], "from": spot("aurora"), "into": [cost("run-2", "fuel")]})
    books.add("ship-lost", 70, "lose", f"{far} actor=pilot-2", {"cause": "storm", "plant": [{"lot": "ship-2"}]})
    books.add("run-lost", 70, "close", f"{far} lot=run-2 actor=pilot-2", {"into": [{"as": "loss:storm"}]})
    return books, {"fuel": policy([
        purpose("fuel-store", None, "support", title="Fuel store at Aurora"), purpose("ore-run", None, "earn"),
        purpose("smelting", None, "make", "order"), purpose("far-run", None, "explore")], uses=[("fuel", "aurora", "supply")])}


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


WORLD = {"plates": plates, "fuel": fuel, "weeks": weeks}


def main(program):
    for name, make in WORLD.items():
        books, rules = make()
        events, first = HERE / f"{name}.events.ndjson", HERE / f"{next(iter(rules))}.policy.json"
        events.write_text(books.text())
        for title, rule in rules.items():
            (HERE / f"{title}.policy.json").write_text(json.dumps(rule, indent=1) + "\n")
        run = subprocess.run([program, "book", events, first], capture_output=True, text=True)
        if run.returncode:
            sys.exit(f"{name}: {run.stderr.strip()}")
        (HERE / f"{name}.ndjson").write_text(run.stdout)


if __name__ == "__main__":
    main(sys.argv[1])
