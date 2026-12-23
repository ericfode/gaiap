"""One invented week of a pilot with one ship, and the policy to read it with."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "book"))

from say import asset, cash, good, into, till

CR, HOUR = 100, 3_600_000
WEEK, START = 168 * HOUR, 1_793_577_600_000
SHIP, TRIPS, TIME, FUEL, ORE, PRICE = "ship:hauler-1", 10, 16, 80 * CR, 60, 2 * CR


def event(name, hour, kind, data, **at):
    when = str(int(START + hour * HOUR))
    return {"format": "gaiap-event/1", "entity": "pilot-1", "source": "books", "epoch": "s1", "id": name, "kind": kind, "effectiveMs": when, "observedMs": when, "admittedMs": when,
            "revision": 1, "corrects": None, "evidence": [f"receipt-{name}"], "at": at, "data": data}


def events():
    out = []
    tell = lambda *row, **at: out.append(event(*row, **at))
    tell("start", 0, "open", {"balances": [cash(400 * CR)], "plant": [asset(SHIP, 700 * CR, item="hauler", place="foundry")]})
    for i in range(TRIPS):
        trip, begin = f"trip-{i + 1}", 1 + TIME * i
        at = {"lot": trip, "purpose": "mine", "actor": "pilot-1", "place": "foundry"}
        tell(f"{trip}-go", begin, "begin", {"as": "run", "with": SHIP}, **at)
        tell(f"{trip}-fuel", begin, "spend", {"by": [cash(FUEL)], "into": [into(trip, "fuel")]}, party="yard", **at)
        tell(f"{trip}-ore", begin + TIME, "yield", {"how": "mined", "goods": [good("ore", ORE)], "to": {"place": "foundry"}, "final": True}, **at)
        tell(f"{trip}-sale", begin + TIME, "sell", {"goods": [good("ore", ORE, ORE * PRICE)], "by": [cash()], "from": {"place": "foundry"}}, party="yard", **at)
        tell(f"{trip}-hours", begin + TIME, "work", {"time": [{"as": "work", "amount": str(TIME * HOUR), "lot": SHIP}]}, lot=trip, purpose="mine", actor="pilot-1")
    tell("count", 168, "count", {"cash": [till(800 * CR)], "goods": [good("ore", 0, place="foundry")]}, actor="pilot-1")
    return out


def spot(item, place, units):
    return {"item": item, "place": place, "units": str(units)}


def quote(item, side, place, price, depth):
    return {"item": item, "place": place, "side": side, "price": str(price * CR), "depth": str(depth), "atMs": str(START + WEEK)}


def way(name, gives, *needs, fees=0, ship=None, hours=0, most=None):
    return {"id": name, "gives": spot(*gives), "needs": [spot(*need) for need in needs], "fees": str(fees * CR), "ship": ship, "hoursMs": str(hours * HOUR), "most": most and str(most)}


def purpose(name, title, aim="earn", goals=(), **words):
    return {"id": name, "parent": None, "title": title, "level": "standing", "aim": aim, "goals": [{"metric": metric, "amount": str(amount)} for metric, amount in goals], "revisions": [], **words}


def policy(**words):
    end = str(START + WEEK)
    return {
        "format": "gaiap-policy/1", "entity": "pilot-1", "period": {"fromMs": str(START), "toMs": end, "knownByMs": end}, "pools": "place", "materiality": "1000", "turnMs": str(WEEK),
        "purposes": [purpose("mine", "Mine ore")],
        "places": [{"id": name, "parent": None, "kind": kind} for name, kind in (("aurora", "station"), ("foundry", "refinery"), ("treasury", "account"))],
        "parties": [{"id": "pilot-1", "kind": "member"}, {"id": "yard", "kind": "autonomous"}], "uses": [],
        "quotes": [quote("fuel", "ask", "foundry", 5, 1000), quote("plate", "ask", "foundry", 6, 200), quote("ore", "sold", "foundry", 2, 600), quote("plate", "bid", "aurora", 12, 60), quote("plate", "sold", "aurora", 12, 60)],
        "ways": [way("carry-plates", ("plate", "aurora", 30), ("plate", "foundry", 30), ("fuel", "foundry", 16), ship="hauler", hours=TIME)], **words}


def files():
    return {"pilot/policy.json": json.dumps(policy(), indent=1) + "\n", "pilot/events.ndjson": "".join(json.dumps(event, separators=(",", ":")) + "\n" for event in events())}
