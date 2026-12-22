"""Write one invented week of a pilot with one ship, and the policy to read it with."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "book"))

from say import asset, cash, good, into, till

CR, HOUR = 100, 3_600_000
WEEK, START = 168 * HOUR, 1_793_577_600_000
SHIP, TRIPS, TIME, FUEL, ORE, PRICE = "ship:hauler-1", 10, 16, 80 * CR, 60, 2 * CR


def events():
    out = []

    def tell(name, hour, kind, data, **at):
        when = str(int(START + hour * HOUR))
        out.append({"format": "gaiap-event/1", "entity": "pilot-1", "source": "books", "epoch": "s1", "id": name, "kind": kind, "effectiveMs": when, "observedMs": when, "admittedMs": when,
                    "revision": 1, "corrects": None, "evidence": [f"receipt-{name}"], "at": at, "data": data})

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


def policy():
    end = str(START + WEEK)
    spot = lambda item, place, units: {"item": item, "place": place, "units": str(units)}
    quotes = [("fuel", "ask", "foundry", 5, 1000), ("plate", "ask", "foundry", 6, 200), ("ore", "sold", "foundry", 2, 600), ("plate", "bid", "aurora", 12, 60)]
    return {
        "format": "gaiap-policy/1", "entity": "pilot-1", "period": {"fromMs": str(START), "toMs": end, "knownByMs": end}, "pools": "place", "materiality": "1000", "turnMs": str(WEEK),
        "purposes": [{"id": "mine", "parent": None, "title": "Mine ore", "level": "standing", "aim": "earn", "goals": [], "revisions": []}],
        "places": [{"id": name, "parent": None, "kind": kind} for name, kind in (("aurora", "station"), ("foundry", "refinery"), ("treasury", "account"))],
        "parties": [{"id": "pilot-1", "kind": "member"}, {"id": "yard", "kind": "autonomous"}], "uses": [],
        "quotes": [{"item": item, "place": place, "side": side, "price": str(price * CR), "depth": str(depth), "atMs": end} for item, side, place, price, depth in quotes],
        "ways": [{"id": "carry-plates", "gives": spot("plate", "aurora", 30), "needs": [spot("plate", "foundry", 30), spot("fuel", "foundry", 16)], "fees": "0", "ship": "hauler", "hoursMs": str(TIME * HOUR), "most": None}]}


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "pilot"
    target.mkdir(parents=True, exist_ok=True)
    (target / "policy.json").write_text(json.dumps(policy(), indent=1) + "\n")
    (target / "events.ndjson").write_text("".join(json.dumps(event, separators=(",", ":")) + "\n" for event in events()))
