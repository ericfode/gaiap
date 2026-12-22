"""Write four invented weeks in which one faction turns ore into plates and buys a ship from what is left."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "book"))

from say import asset, cash, good, into, till

CR, HOUR = 100, 3_600_000
WEEK = 7 * 24 * HOUR
START = 1_793_577_600_000
FOUNDRY, AURORA = {"place": "foundry"}, {"place": "aurora"}
MINERS = {1: [1], 2: [1], 3: [1, 4], 4: [1, 4]}
CARRIERS = {1: [2], 2: [2, 3], 3: [2, 3], 4: [2, 3]}
BOUGHT_ORE = {2: 200}
BOUGHT_SHIP = {1: 3, 2: 4}
PURPOSES = [("plates", "Plates from our own ore", "initiative", "earn", None), ("bring-ore", "Bring ore to Foundry", "standing", "make", "plates"),
            ("smelt", "Make plates", "standing", "make", "plates"), ("sell-plates", "Sell plates at Aurora", "standing", "earn", "plates")]
WAYS = [("mine-ore", ("ore", "foundry", 20), [("fuel", "foundry", 4)], 0, "hauler", 4),
        ("make-plate", ("plate", "foundry", 1), [("ore", "foundry", 2)], 1 * CR, None, 0),
        ("carry-plates", ("plate", "aurora", 10), [("plate", "foundry", 10), ("fuel", "foundry", 4)], 0, "hauler", 4)]


class Weeks:
    def __init__(self):
        self.events, self.cash, self.goods = [], 2000 * CR, {}

    def tell(self, name, when, kind, data, **at):
        self.events.append({"format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind,
                            "effectiveMs": str(when), "observedMs": str(when), "admittedMs": str(when), "revision": 1, "corrects": None,
                            "evidence": [f"receipt-{name}"], "at": at, "data": data})

    def buy(self, name, when, item, units, each, **at):
        self.cash -= units * each
        self.tell(name, when, "buy", {"goods": [good(item, units, units * each)], "by": [cash()]}, place="foundry", party="kestrel", **at)

    def run(self, name, when, ship, purpose, pilot, start, end):
        at = {"purpose": purpose, "actor": pilot}
        self.buy(f"{name}-fuel", when, "fuel", 40, 5 * CR, **at)
        self.tell(f"{name}-start", when + HOUR, "begin", {"as": "run", "with": f"ship:hauler-{ship}", **start}, lot=name, place="foundry", **at)
        self.tell(f"{name}-burn", when + HOUR, "use", {"goods": [good("fuel", 40)], "from": FOUNDRY, "into": [into(name, "fuel")]}, place="foundry", **at)
        self.tell(f"{name}-land", when + 41 * HOUR, "yield", {**end, "final": True}, lot=name, **at)
        self.tell(f"{name}-hours", when + 41 * HOUR, "work", {"time": [{"as": "work", "amount": str(40 * HOUR), "lot": f"ship:hauler-{ship}"}]}, **at)

    def week(self, number):
        begin = START + (number - 1) * WEEK
        plates, ore = 100 * len(CARRIERS[number]), 200 * len(CARRIERS[number])
        for ship in MINERS[number]:
            self.run(f"ore-{number}-{ship}", begin + HOUR, ship, "bring-ore", f"pilot-{ship}", {}, {"goods": [good("ore", 200)], "to": FOUNDRY})
        if number in BOUGHT_ORE:
            self.buy(f"ore-{number}-bought", begin + 42 * HOUR, "ore", BOUGHT_ORE[number], 2 * CR, purpose="smelt", actor="pilot-5")
        job, at = f"plates-{number}", {"place": "foundry", "purpose": "smelt", "actor": "pilot-5"}
        self.tell(f"{job}-start", begin + 43 * HOUR, "begin", {"as": "job", "goods": [good("ore", ore)], "from": FOUNDRY, "makes": [good("plate", plates)], "recipe": "plate-from-ore", "with": "smelter-1"}, lot=job, **at)
        self.tell(f"{job}-fee", begin + 43 * HOUR, "spend", {"by": [cash(plates * CR)], "into": [into(job, "fee")]}, party="yard", **at)
        self.cash -= plates * CR
        self.tell(f"{job}-done", begin + 67 * HOUR, "yield", {"used": [good("ore", ore)], "goods": [good("plate", plates)], "to": FOUNDRY, "final": True}, lot=job, **at)
        for ship in CARRIERS[number]:
            load = [good("plate", 100)]
            self.run(f"sale-{number}-{ship}", begin + 70 * HOUR, ship, "sell-plates", f"pilot-{ship}", {"goods": load, "from": FOUNDRY}, {"how": "landed", "goods": load, "to": AURORA})
            self.tell(f"sale-{number}-{ship}-paid", begin + 112 * HOUR, "sell", {"goods": [good("plate", 100, 1200 * CR)], "by": [cash()]}, place="aurora", purpose="sell-plates", actor=f"pilot-{ship}", party="vega")
            self.cash += 1200 * CR
        if number in BOUGHT_SHIP:
            ship = BOUGHT_SHIP[number]
            self.cash -= 700 * CR
            self.tell(f"hauler-{ship}", begin + 160 * HOUR, "buy", {"plant": [asset(f"ship:hauler-{ship}", 700 * CR, item="hauler", **FOUNDRY)], "by": [cash()]}, place="foundry", purpose="plates", actor="pilot-5", party="yard")
        self.tell(f"count-{number}", begin + WEEK, "count", {"cash": [till(self.cash)], "goods": [good(item, 0, place=place) for item, place in (("fuel", "foundry"), ("ore", "foundry"), ("plate", "foundry"), ("plate", "aurora"))]}, actor="pilot-5")


def policy(number):
    end, sold = START + number * WEEK, 100 * len(CARRIERS[number])
    quotes = [("fuel", "foundry", "ask", 5, 1000), ("ore", "foundry", "ask", 2, 400), ("plate", "foundry", "ask", 6, 200), ("hauler", "foundry", "ask", 700, 5),
              ("ore", "foundry", "sold", 2, 500), ("plate", "foundry", "sold", 7, 300), ("plate", "aurora", "bid", 12, 200 - sold)]
    spot = lambda item, place, units: {"item": item, "place": place, "units": str(units)}
    return {
        "format": "gaiap-policy/1", "entity": "lantern", "period": {"fromMs": str(end - WEEK), "toMs": str(end), "knownByMs": str(end)},
        "pools": "place", "materiality": str(10 * CR), "turnMs": str(WEEK), "reserve": str(2000 * CR), "target": {"title": "Second smelter", "price": str(4000 * CR)},
        "purposes": [{"id": name, "parent": parent, "title": title, "level": level, "aim": aim, "goals": [{"metric": "plates-sold", "amount": str(sold)}] if name == "sell-plates" else [],
                      "plan": [{"measure": "units:plate", "amount": str(sold)}, {"measure": "received", "amount": str(sold * 12 * CR)}] if name == "sell-plates" else [],
                      "revisions": []} for name, title, level, aim, parent in PURPOSES],
        "places": [{"id": "foundry", "parent": None, "kind": "refinery"}, {"id": "aurora", "parent": None, "kind": "station"}, {"id": "treasury", "parent": None, "kind": "account"}],
        "parties": [{"id": f"pilot-{pilot}", "kind": "member"} for pilot in range(1, 6)] + [{"id": "vega", "kind": "independent"}, {"id": "kestrel", "kind": "independent"}, {"id": "yard", "kind": "autonomous"}],
        "uses": [{"item": "fuel", "place": None, "designation": "supply"}, {"item": "ore", "place": None, "designation": "supply"}, {"item": "plate", "place": None, "designation": "sale"}],
        "quotes": [{"item": item, "place": place, "side": side, "price": str(price * CR), "depth": str(depth), "atMs": str(end)} for item, place, side, price, depth in quotes if depth],
        "ways": [{"id": name, "gives": spot(*gives), "needs": [spot(*need) for need in needs], "fees": str(fees), "ship": ship, "hoursMs": str(hours * HOUR), "most": None}
                 for name, gives, needs, fees, ship, hours in WAYS]}


def files():
    weeks = Weeks()
    plant = [asset(f"ship:hauler-{ship}", 700 * CR, item="hauler", **FOUNDRY) for ship in (1, 2)] + [asset("smelter-1", 2000 * CR, item="smelter", **FOUNDRY)]
    weeks.tell("start", START, "open", {"balances": [cash(weeks.cash)], "plant": plant})
    for number in range(1, 5):
        weeks.week(number)
    lines = "".join(json.dumps(event, separators=(",", ":")) + "\n" for event in weeks.events)
    return {"events.ndjson": lines, **{f"week-{number}.policy.json": json.dumps(policy(number), indent=1) + "\n" for number in range(1, 5)}}


if __name__ == "__main__":
    for name, text in files().items():
        (HERE / name).write_text(text)
