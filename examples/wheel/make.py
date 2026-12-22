"""Write small invented cases that ask one thing: does what is left over make the next week larger?"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "book"))

from say import asset, cash, good, into, line, till

CR, HOUR = 100, 3_600_000
WEEK = 7 * 24 * HOUR
START = 1_793_577_600_000
FOUNDRY, AURORA = {"place": "foundry"}, {"place": "aurora"}
TRADE, STATION = "sell-plates", "keep-aurora"


class Case:
    def __init__(self, ships, stock=(), start=START):
        self.events, self.cash, self.end, self.quotes, self.goals, self.plans, self.spare, self.wishes = [], 5000 * CR, START, [], {}, {}, {}, {}
        plant = [asset(f"ship:hauler-{ship}", 700 * CR, item="hauler", **FOUNDRY) for ship in range(1, ships + 1)] + [asset("smelter-1", 2000 * CR, item="smelter", **FOUNDRY)]
        goods = [good(item, units, units * each, **FOUNDRY) for item, units, each in stock]
        self.tell("start", start, "open", {"balances": [cash(self.cash)], "plant": plant, **({"goods": goods} if goods else {})})

    def tell(self, name, when, kind, data, **at):
        self.events.append({"format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind,
                            "effectiveMs": str(when), "observedMs": str(when), "admittedMs": str(when), "revision": 1, "corrects": None,
                            "evidence": [f"receipt-{name}"], "at": at, "data": data})

    @property
    def week(self):
        return (self.end - START) // WEEK + 1

    def at(self, hours):
        return self.end + int(hours * HOUR)

    def pays(self, amount):
        self.cash -= amount
        return [cash(amount)]

    def buy(self, item, units, each, purpose=TRADE, name="buy"):
        self.tell(f"{name}-{item}-{self.week}", self.at(1), "buy", {"goods": [good(item, units, units * each)], "by": self.pays(units * each)}, place="foundry", purpose=purpose, actor="pilot-1", party="kestrel")

    def trips(self, *ships, plates=100, each=12 * CR, ask=6 * CR, fuel=5 * CR, bought=None, beside=(), name="buy"):
        self.buy("plate", plates * len(ships), ask, name=name)
        self.buy("fuel", bought or 40 * len(ships), fuel, name=name)
        for ship in ships:
            self.carry(ship, "plate", plates, each, beside=beside)

    def carry(self, ship, item, units, each=None, start=60, hours=40, beside=()):
        trip, load, at = f"sale-{self.week}-{ship}", [good(*row) for row in ((item, units), *beside)], {"purpose": TRADE, "actor": f"pilot-{ship}"}
        self.tell(f"{trip}-start", self.at(start), "begin", {"as": "run", "with": f"ship:hauler-{ship}", "goods": load, "from": FOUNDRY}, lot=trip, place="foundry", **at)
        self.tell(f"{trip}-burn", self.at(start), "use", {"goods": [good("fuel", 40)], "from": FOUNDRY, "into": [into(trip, "fuel")]}, place="foundry", **at)
        self.tell(f"{trip}-land", self.at(start + hours), "yield", {"how": "landed", "goods": load, "to": AURORA, "final": True}, lot=trip, **at)
        self.work(ship, trip, start + hours, hours)
        if each:
            self.sell(item, units, each, trip, f"pilot-{ship}", hour=start + hours + 1)

    def work(self, ship, name, end, hours=40):
        self.tell(f"{name}-hours", self.at(end), "work", {"time": [{"as": "work", "amount": str(hours * HOUR), "lot": f"ship:hauler-{ship}"}]}, purpose=TRADE, actor=f"pilot-{ship}")

    def sell(self, item, units, each, name, pilot="pilot-1", place="aurora", hour=101):
        self.cash += units * each
        self.tell(f"{name}-paid", self.at(hour), "sell", {"goods": [good(item, units, units * each)], "by": [cash()]}, place=place, purpose=TRADE, actor=pilot, party="vega")

    def earn(self, what, amount):
        self.cash += amount
        self.tell(f"{what}-{self.week}", self.at(51), "earn", {"services": [line(what, amount)], "by": [cash()]}, place="foundry", purpose=STATION, actor="pilot-6", party="guests")

    def make(self, item, units, fee, *parts):
        job, at = f"{item}-{self.week}", {"place": "foundry", "purpose": TRADE, "actor": "pilot-5"}
        used = [good(part, count) for part, count in parts]
        self.tell(f"{job}-start", self.at(43), "begin", {"as": "job", "goods": used, "from": FOUNDRY, "makes": [good(item, units)], "recipe": f"make-{item}", "with": "smelter-1"}, lot=job, **at)
        self.tell(f"{job}-fee", self.at(43), "spend", {"by": self.pays(fee), "into": [into(job, "fee")]}, party="yard", **at)
        self.tell(f"{job}-done", self.at(50), "yield", {"used": used, "goods": [good(item, units)], "to": FOUNDRY, "final": True}, lot=job, **at)

    def dig(self, ship, ore):
        trip, at = f"ore-{self.week}", {"purpose": TRADE, "actor": f"pilot-{ship}"}
        self.tell(f"{trip}-start", self.at(2), "begin", {"as": "run", "with": f"ship:hauler-{ship}"}, lot=trip, place="foundry", **at)
        self.tell(f"{trip}-burn", self.at(2), "use", {"goods": [good("fuel", 40)], "from": FOUNDRY, "into": [into(trip, "fuel")]}, place="foundry", **at)
        self.tell(f"{trip}-land", self.at(42), "yield", {"goods": [good("ore", ore)], "to": FOUNDRY, "final": True}, lot=trip, **at)
        self.work(ship, trip, 42)

    def ship(self, *numbers, hour=160, each=700 * CR):
        for number in numbers:
            self.tell(f"hauler-{number}", self.at(hour), "buy", {"plant": [asset(f"ship:hauler-{number}", each, item="hauler", **FOUNDRY)], "by": self.pays(each)}, place="foundry", purpose=self.spare.get(number, TRADE), actor="pilot-5", party="yard")

    def order(self, amount):
        self.cash -= amount
        self.tell(f"order-{self.week}", self.at(3), "begin", {"as": "bid", "cash": [till(amount)]}, lot=f"order-{self.week}", place="foundry", purpose=TRADE, actor="pilot-5")

    def close(self, bids=(), offers=(), counted=True, **asks):
        self.end += WEEK
        rows = [(item, "foundry", "ask", price, 9000) for item, price in {"fuel": 5 * CR, "plate": 6 * CR, "hauler": 700 * CR, **asks}.items() if price]
        rows += [(item, place, side, price, units) for side, found in (("bid", bids), ("ask", offers)) for item, place, price, units in found]
        self.quotes += [{"item": item, "place": place, "side": side, "price": str(price), "depth": str(units), "atMs": str(self.end)} for item, place, side, price, units in rows]
        if counted:
            self.tell(f"count-{self.week - 1}", self.end, "count", {"cash": [till(self.cash)]}, actor="pilot-5")

    def policy(self, **more):
        purposes = [("trade", None, "Trade in plates", "earn"), (TRADE, "trade", "Sell plates at Aurora", "earn"), (STATION, None, "Keep Aurora open", "serve"), *[(plan, "trade", plan, "earn") for plan in self.plans]]
        ways = [("carry-plates", ("plate", "aurora", 100), [("plate", "foundry", 100), ("fuel", "foundry", 40)], 0, "hauler", 40)]
        spot = lambda item, place, units: {"item": item, "place": place, "units": str(units)}
        return {
            "format": "gaiap-policy/1", "entity": "lantern", "period": {"fromMs": str(self.end - WEEK), "toMs": str(self.end), "knownByMs": str(self.end)},
            "pools": "place", "materiality": str(10 * CR), "turnMs": str(WEEK),
            "purposes": [{"id": name, "parent": parent, "title": title, "level": "standing", "aim": aim, "goals": self.goals.get(name, []), "plan": self.plans.get(name, []), "revisions": []} for name, parent, title, aim in purposes],
            "places": [{"id": "foundry", "parent": None, "kind": "refinery"}, {"id": "aurora", "parent": None, "kind": "station"}, {"id": "treasury", "parent": None, "kind": "account"}],
            "parties": [{"id": f"pilot-{pilot}", "kind": "member"} for pilot in range(1, 8)] + [{"id": name, "kind": "independent"} for name in ("vega", "kestrel", "guests")] + [{"id": "yard", "kind": "autonomous"}],
            "quotes": self.quotes,
            "ways": [{"id": name, "gives": spot(*gives), "needs": [spot(*need) for need in needs], "fees": str(fees), "ship": ship, "hoursMs": str(hours * HOUR), "most": None} for name, gives, needs, fees, ship, hours in ways], **self.wishes, **more}


CASES = {}


def told(*ships, **more):
    def keep(build):
        def case():
            made = Case(*ships, **more)
            build(made)
            return made
        CASES[build.__name__.replace("_", "-")] = case
        return case
    return keep


@told(1, stock=[("crystal", 600, 0)])
def old_stock(case):
    for week in (1, 2, 3):
        case.make("lamp", 100 * week, 100 * week * CR, ("crystal", 100 * week))
        case.trips(1)
        case.sell("lamp", 100 * week, 12 * CR, f"lamps-{week}", place="foundry")
        case.close()


@told(1)
def loan(case):
    case.trips(1)
    case.cash += 2100 * CR
    case.tell("loan-1", case.at(150), "collect", {"from": [line("borrowed", 2100 * CR, dueMs=str(case.at(9000)))], "to": [cash()]}, party="vega", lot="loan-1", actor="pilot-5")
    case.ship(2, 3, 4)
    case.close()
    case.trips(1, 2, 3, 4)
    case.close()
    case.trips(1, 2, 3, 4)
    case.ship(5)
    case.close()
    case.trips(1, 2, 3, 4, 5)
    case.close()


@told(1)
def dear(case):
    case.trips(1)
    case.close()
    case.trips(1, each=24 * CR, ask=12 * CR, fuel=10 * CR)
    case.close(fuel=10 * CR, plate=12 * CR)


@told(2)
def lower_bid(case):
    bids = [("plate", "aurora", 12 * CR, 200), ("plate", "aurora", 9 * CR, 500)]
    case.trips(1, 2)
    case.ship(3)
    case.close(bids=bids)
    case.trips(1, 2)
    case.trips(3, each=9 * CR, name="more")
    case.close(bids=bids)


@told(2, stock=[("ore", 400, 2 * CR)])
def carried(case):
    quotes = {"offers": [("ore", "aurora", 9 * CR, 500)], "bids": [("plate", "aurora", 12 * CR, 100)], "ore": 2 * CR}
    case.buy("fuel", 80, 5 * CR)
    case.carry(1, "ore", 300)
    case.carry(2, "ore", 100)
    case.close(**quotes)
    case.buy("ore", 100, 2 * CR)
    case.trips(1, beside=[("ore", 100)])
    case.close(**quotes)


@told(2)
def idle(case):
    case.trips(1, 2)
    case.ship(3)
    case.close()
    case.trips(1, 2)
    case.close()


@told(3, stock=[("plate", 50, 6 * CR)])
def replaced(case):
    for ships in ((1, 2, 3), (1, 2, 3), (1, 2), (1, 2, 4)):
        case.trips(*ships)
        case.tell(f"rent-{case.week}", case.at(5), "spend", {"by": case.pays(100 * CR), "into": [line("upkeep")]}, place="foundry", purpose=TRADE, party="yard")
        if case.week == 2:
            case.tell("raid", case.at(120), "lose", {"plant": [asset("ship:hauler-3")], "goods": [good("plate", 50, **FOUNDRY)], "cause": "combat"}, purpose=TRADE, actor="pilot-3")
        if case.week == 3:
            case.ship(4)
        case.close()


@told(2)
def trade_up(case):
    case.trips(1, 2)
    case.close()
    case.trips(1, 2)
    case.cash += 500 * CR
    case.tell("old-hauler", case.at(159), "sell", {"plant": [asset("ship:hauler-2", 500 * CR)], "by": [cash()]}, place="foundry", purpose=TRADE, party="kestrel")
    case.tell("freighter", case.at(160), "buy", {"plant": [asset("ship:hauler-3", 1400 * CR, item="freighter", **FOUNDRY)], "by": case.pays(1400 * CR)}, place="foundry", purpose=TRADE, party="yard")
    case.close()
    case.trips(1)
    case.trips(3, plates=200, name="more")
    case.close()


@told(1)
def dock(case):
    case.trips(1)
    case.close()
    case.trips(1)
    for name, price, place in (("dock", 500, FOUNDRY), ("depot", 100, AURORA)):
        case.tell(name, case.at(150), "buy", {"plant": [asset(f"{name}-1", price * CR, item=name, **place)], "by": case.pays(price * CR)}, purpose=STATION, party="yard")
    case.close()
    case.trips(1)
    case.earn("berth", 300 * CR)
    case.close()


def station(case, *weeks):
    case.goals = {STATION: [{"metric": "guests", "amount": "100"}]}
    for guests in weeks:
        case.trips(1, 2)
        if guests:
            case.tell(f"supplies-{case.week}", case.at(5), "spend", {"by": case.pays(5 * guests * CR), "into": [line("supplies")]}, purpose=STATION, place="aurora", actor="pilot-6", party="kestrel")
            case.tell(f"guests-{case.week}", case.at(150), "achieve", {"results": [{"metric": "guests", "amount": str(guests)}]}, purpose=STATION, place="aurora")
        case.close()


@told(2)
def closed(case):
    station(case, 100, 0)


@told(4, stock=[("fuel", 40, 0)])
def own_fuel(case):
    case.dig(4, 200)
    case.make("fuel", 120, 60 * CR, ("ore", 200))
    case.trips(1, 2, 3, bought=40)
    case.close()


@told(2)
def two_haulers(case):
    case.trips(1)
    case.close()
    case.trips(1, 2, plates=50)
    case.close()


@told(0, stock=[("water", 8, 10 * CR)])
def water(case):
    for price in (10, 14):
        case.tell(f"drinks-{case.week}", case.at(50), "use", {"goods": [good("water", 4)], "into": [line("supplies")]}, place="foundry", purpose=STATION, actor="pilot-6")
        case.earn("berth", 52 * CR)
        case.close(water=price * CR)


@told(1)
def unsure(case):
    case.trips(1)
    case.close()
    case.trips(1)
    case.cash -= 100 * CR
    case.close()


@told(1)
def unpriced(case):
    case.trips(1)
    case.close()
    case.trips(1)
    case.buy("spice", 50, 4 * CR)
    case.sell("spice", 50, 10 * CR, "spice-2", place="foundry")
    case.close()


@told(2)
def saved_up(case):
    case.wishes = {"reserve": str(7800 * CR), "target": {"title": "Two more haulers", "price": str(1400 * CR)}}
    for week in (1, 2):
        case.trips(1, 2)
        case.close()
    case.trips(1, 2)
    case.ship(3, 4)
    case.close()
    case.order(300 * CR)
    case.trips(1, 2, 3, 4)
    case.close()


def files():
    for name, build in CASES.items():
        case = build()
        yield f"{name}.ndjson", "".join(json.dumps(event, separators=(",", ":")) + "\n" for event in case.events)
        yield f"{name}.policy.json", json.dumps(case.policy(), separators=(",", ":")) + "\n"


if __name__ == "__main__":
    for name, text in files():
        (Path(sys.argv[1]) / name).write_text(text)
