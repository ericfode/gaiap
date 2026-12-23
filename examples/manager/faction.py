"""Write one invented week of a faction with 312 ships, trip by trip, and the policy to read it with: python3 examples/manager/faction.py FOLDER"""

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "book"))

from say import asset, cash, good, into, line, till

CR, HOUR, MINUTE = 100, 3_600_000, 60_000
WEEK = 168 * HOUR
START = 1_793_577_600_000
WORD = 0xFFFFFFFF
SPREAD = {"goods": 0.1, "fees": 0.12, "repairs": 0.75, "fuel": 0.13, "sales": 0.3}
COST = {"hauler": 1_245_000, "freighter": 2_490_000, "corvette": 2_490_000, "liner": 1_800_000, "cutter": 900_000, "driller": 1_500_000}
PURSE, RESERVE, GOAL, UNEXPLAINED = 20_548_960, 12_000_000, 48_000_000, 121_845
WATER, WATER_ASK = (25, 15), 840
JOBS = {
    "exchange": {"title": "Exchange", "aim": "earn", "kind": "hauler", "ships": 64, "trips": 320, "seed": 11, "starts": 0, "hours": 33, "stops": ["quarry", "foundry", "aurora"], "lost": [(2, 0.45)], "steps": [
        ("ore", "goods", 0, -7_680_000), ("fuel", "fuel", 0, -512_000), ("works", "fees", 1, -1_280_000), ("fuel", "fuel", 1, -960_000),
        ("plate", "sales", 2, 21_484_275), ("listing", "fees", 2, -215_040), ("repairs", "repairs", 2, -352_000), ("fuel", "fuel", 2, -832_000)]},
    "guests": {"title": "Guests", "aim": "earn", "kind": "liner", "ships": 38, "trips": 190, "seed": 5, "starts": 17, "hours": 30, "stops": ["borealis", "quarry", "aurora"], "lost": [], "steps": [
        ("food", "goods", 0, -3_040_000), ("fuel", "fuel", 0, -760_000), ("water", "given", 1, 0), ("fuel", "fuel", 1, -600_000),
        ("rooms", "sales", 2, 6_129_680, 0.28), ("drinks", "sales", 2, 3_680_000, 0.4), ("power", "fees", 2, -1_748_020)]},
    "salvage": {"title": "Salvage", "aim": "earn", "kind": "cutter", "ships": 22, "trips": 44, "seed": 9, "starts": 0, "hours": 80, "stops": ["aurora", "wrecks", "foundry"], "lost": [], "steps": [
        ("fuel", "fuel", 0, -528_000), ("cutting", "fees", 1, -440_000, 0.4), ("fuel", "fuel", 1, -616_000),
        ("scrap", "sales", 2, 3_111_865, 1.35), ("yard", "fees", 2, -120_000), ("repairs", "repairs", 2, -360_000)]},
    "freight": {"title": "Freight", "aim": "move", "kind": "freighter", "ships": 52, "trips": 208, "seed": 21, "starts": 0, "hours": 41, "stops": ["kestrel", "borealis", "kestrel"], "lost": [], "steps": [
        ("docking", "fees", 0, -208_000), ("fuel", "fuel", 0, -1_456_000), ("fares", "sales", 1, 6_121_130, 0.24), ("docking", "fees", 1, -208_000),
        ("late", "fees", 1, -246_515, 0.5, 14), ("fuel", "fuel", 1, -1_248_000), ("repairs", "repairs", 2, -624_000)]},
    "ice": {"title": "Deep ice", "aim": "make", "kind": "driller", "ships": 30, "trips": 114, "seed": 31, "starts": 0, "hours": 30, "stops": ["quarry", "ice-field", "quarry"], "lost": [], "steps": [
        ("fuel", "fuel", 0, -1_026_000), ("drills", "repairs", 1, -912_000), ("fuel", "fuel", 1, -1_482_000), ("refining", "fees", 2, -570_000),
        ("docking", "fees", 2, -321_890), ("ice", "sales", 2, 2_940_625), ("water", "given", 2, 0)]},
    "vega": {"title": "Vega", "aim": "earn", "kind": "hauler", "ships": 6, "trips": 30, "seed": 3, "starts": 0, "hours": 33, "stops": ["aurora", "vega-dock", "aurora"], "lost": [], "steps": [
        ("fuel", "fuel", 0, -420_000), ("ore", "sales", 1, 600_000), ("fuel", "fuel", 1, -480_000)]},
    "guard": {"title": "Guard", "aim": "defend", "kind": "corvette", "ships": 28, "trips": 84, "seed": 17, "starts": 0, "hours": 55, "stops": ["aurora", "borealis", "aurora"], "lost": [(0, 0.7)], "steps": [
        ("fuel", "fuel", 0, 0), ("fuel", "fuel", 1, 0)]},
    "outer": {"title": "Outer run", "aim": "earn", "kind": "freighter", "ships": 46, "trips": 138, "seed": 41, "starts": 0, "hours": 55, "stops": ["aurora", "borealis", "far-reach"], "lost": [(1, 0.62), (1, 0.8)], "steps": [
        ("parcel", "goods", 0, -2_484_000), ("fuel", "fuel", 0, -552_000), ("parcel", "sales", 1, 4_002_000, 0.24), ("repairs", "repairs", 1, -138_000), ("fuel", "fuel", 1, -1_932_000),
        ("toll", "fees", 2, -690_000), ("charter", "sales", 2, 1_285_010, 0.5), ("repairs", "repairs", 2, -828_000), ("fuel", "fuel", 2, -1_197_235)]},
}
UNITS = {"ore": 120, "plate": 60, "food": 40, "scrap": 80, "ice": 100, "parcel": 100}
IDLE = 26
SERVICES = {"rooms", "drinks", "fares", "charter"}
PARTY = {"plate": "vega", "ore": "kestrel", "scrap": "yard", "ice": "yard", "parcel": "vega", "rooms": "travellers", "drinks": "travellers", "fares": "travellers", "charter": "travellers"}


def signed(x):
    x &= WORD
    return x - (1 << 32) if x >> 31 else x


def dice(seed):
    state = signed(seed)

    def roll():
        nonlocal state
        state = signed(state + 0x6D2B79F5)
        t = signed((state ^ ((state & WORD) >> 15)) * (1 | state))
        t = signed(t + signed((t ^ ((t & WORD) >> 7)) * (61 | t))) ^ t
        return ((t ^ ((t & WORD) >> 14)) & WORD) / 4294967296
    return roll


def bell(roll):
    while True:
        x = math.sqrt(-2 * math.log(1 - roll())) * math.cos(2 * math.pi * roll())
        if abs(x) <= 2.4:
            return x


def share(total, weights):
    whole = 0.0
    for weight in weights:
        whole += weight
    exact = [total * weight / (whole or 1) for weight in weights]
    parts = [math.trunc(x) for x in exact]
    left = total - sum(parts)
    for i in sorted(range(len(parts)), key=lambda i: (-abs(exact[i] - parts[i]), i))[:abs(left)]:
        parts[i] += 1 if left > 0 else -1
    return parts


def gone(job):
    return {math.floor((i + 0.6) * job["trips"] / len(job["lost"]) * 0.8): loss for i, loss in enumerate(job["lost"])}


def amounts(job):
    roll, lost, columns = dice(job["seed"]), gone(job), []
    for name, kind, leg, total, *rest in job["steps"]:
        spread, hits = rest[0] if rest else SPREAD.get(kind, 0), None
        if len(rest) > 1:
            hits = set(sorted(range(job["trips"]), key=lambda i: dice(job["seed"] + i)())[:rest[1]])
        weights = []
        for i in range(job["trips"]):
            weight = math.exp(bell(roll) * spread)
            late = i in lost and leg >= lost[i][0] + (kind != "fuel")
            weights.append(0 if late or hits is not None and i not in hits else weight)
        columns.append(share(total, weights))
    return list(zip(*columns))


class Week:
    def __init__(self):
        self.events, self.cash, self.ships = [], PURSE, []

    def tell(self, name, when, kind, data, **at):
        when = str(START + when)
        self.events.append({"format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind,
                            "effectiveMs": when, "observedMs": when, "admittedMs": when, "revision": 1, "corrects": None,
                            "evidence": [f"receipt-{name}"], "at": {key: value for key, value in at.items() if value}, "data": data})

    def ship(self, kind):
        self.ships.append(kind)
        return len(self.ships)

    def trip(self, name, job, key, ship, pilot, begin, parts, loss):
        kind, legs = job["kind"], job["hours"] * HOUR // 3
        clock, seen = [begin + leg * legs for leg in range(3)], [0, 0, 0]
        base = {"lot": name, "purpose": key, "actor": f"pilot-{pilot}"}
        aboard, spot = {"lot": name}, lambda leg: {"place": job["stops"][leg]}
        landed = key in ("guests", "freight", "guard")

        def say(word, leg, kind_, data, late=0, **at):
            seen[leg] += 1
            self.tell(f"{name}-{word}", clock[leg] + late + seen[leg] * MINUTE, kind_, data, **{**base, "place": job["stops"][leg], **at})

        say("go", 0, "begin", {"as": "run", "with": f"ship:{kind}-{ship}"})
        for at, ((what, sort, leg, *_), amount) in enumerate(zip(job["steps"], parts)):
            word, first = f"{what}-{at + 1}", not landed or key in ("guests", "freight")
            self.cash += amount
            if what == "water" and key == "guests":
                say(word, leg, "move", {"goods": [good("water", WATER[1])], "from": spot(leg), "to": aboard})
            elif sort == "goods":
                say(word, leg, "buy", {"goods": [good(what, UNITS[what], -amount)], "by": [cash()], "to": aboard}, party="kestrel")
            elif what == "works":
                works = {"lot": f"{name}/works", "party": "yard"}
                say("queue", leg, "begin", {"as": "job", "goods": [good("ore", UNITS["ore"])], "from": aboard, "makes": [good("plate", UNITS["plate"])], "recipe": "plate-from-ore"}, lot=works["lot"])
                say(word, leg, "spend", {"by": [cash(-amount)], "into": [into(works["lot"], "fee")]}, **works)
                say("plates", leg, "yield", {"used": [good("ore", UNITS["ore"])], "goods": [good("plate", UNITS["plate"])], "to": spot(leg), "final": True}, lot=works["lot"])
                say("plates-load", leg, "move", {"goods": [good("plate", UNITS["plate"])], "from": spot(leg), "to": aboard}, late=-MINUTE)
            elif sort == "sales" and amount:
                if what in SERVICES:
                    if key == "guests" and not seen[2]:
                        say("served", leg, "use", {"goods": [good("food", UNITS["food"]), good("water", WATER[1])], "from": aboard, "into": [line("supplies")]})
                    say(word, leg, "earn", {"services": [line(what, amount)], "by": [cash()]}, party=PARTY[what])
                    continue
                landed = True
                how, goods = {"plate": "landed", "parcel": "landed", "scrap": "salvaged"}.get(what, "mined"), [good(what, UNITS[what])]
                if key == "ice":
                    goods.append(good("water", WATER[0]))
                say("land", leg, "yield", {"how": how, "goods": goods, "to": spot(leg), "final": True})
                say(word, leg, "sell", {"goods": [good(what, UNITS[what], amount)], "by": [cash()], "from": spot(leg)}, party=PARTY[what])
            elif amount and sort in ("fees", "repairs", "fuel"):
                as_ = {"fees": f"fee:{what}", "repairs": "upkeep", "fuel": "fuel"}[sort]
                side = into(name, as_) if first else line(as_)
                say(word, leg, "spend", {"by": [cash(-amount)], "into": [side]}, party="yard" if sort == "repairs" else "kestrel")
        end = begin + 3 * legs - MINUTE
        if loss:
            end = begin + int((loss[0] + loss[1]) * legs)
            self.tell(f"{name}-lost", end, "lose", {"cause": "raid", "plant": [asset(f"ship:{kind}-{ship}")]}, **{**base, "place": job["stops"][loss[0]]})
        if key in ("guests", "freight", "guard"):
            self.tell(f"{name}-end", end + MINUTE // 2, "close", {"into": [line("kind")]}, place=job["stops"][2], **base)
        self.tell(f"{name}-hours", end + MINUTE // 2, "work", {"time": [{"as": "work", "amount": str(end - begin), "lot": f"ship:{kind}-{ship}"}]}, lot=name, purpose=key, actor=base["actor"])
        return end

    def fly(self, key, job):
        seats = [(self.ship(job["kind"]), len(self.ships)) for _ in range(job["ships"])]
        crew, lost = [[ship, ship] for ship, _ in seats], gone(job)
        for i, parts in enumerate(amounts(job)):
            turn, seat = divmod(i, job["ships"])
            begin = (job["starts"] + turn * job["hours"]) * HOUR + seat * MINUTE
            end = self.trip(f"{key}-{i + 1}", job, key, crew[seat][0], crew[seat][1], begin, parts, lost.get(i))
            if i in lost:
                crew[seat][0] = new = self.ship(job["kind"])
                self.cash -= COST[job["kind"]]
                self.tell(f"ship-{new}", end + HOUR, "buy", {"plant": [asset(f"ship:{job['kind']}-{new}", COST[job["kind"]], item=job["kind"], place="aurora")], "by": [cash()]}, place="aurora", purpose=key, party="yard")

    def write(self):
        for key, job in JOBS.items():
            self.fly(key, job)
            if key == "outer":
                for _ in range(IDLE):
                    self.ship("hauler")
        fleet = [(number, kind) for number, kind in enumerate(self.ships, 1) if not any(event["id"] == f"ship-{number}" for event in self.events if event["kind"] == "buy")]
        self.tell("start", 0, "open", {"balances": [cash(PURSE)], "plant": [asset(f"ship:{kind}-{number}", COST[kind], item=kind, place="aurora") for number, kind in fleet]})
        self.tell("escorts", WEEK - 2 * MINUTE, "achieve", {"results": [{"metric": "trips-escorted", "amount": "212"}]}, purpose="guard", actor="pilot-250")
        self.tell("count", WEEK, "count", {"cash": [till(self.cash - UNEXPLAINED)], "goods": [good("water", 0, place="quarry")]}, actor="pilot-1")
        return sorted(self.events, key=lambda event: (int(event["effectiveMs"]), event["id"]))


def policy():
    end = str(START + WEEK)
    period = {"fromMs": str(START), "toMs": end, "knownByMs": end}
    spot = lambda item, place, units: {"item": item, "place": place, "units": str(units)}
    quotes = [("water", "quarry", "ask", WATER_ASK, 5_000), ("ore", "quarry", "ask", 200, 40_000), ("ore", "foundry", "sold", 250, 40_000), ("plate", "foundry", "sold", 800, 20_000),
              ("plate", "aurora", "bid", 910, 7_200), ("fare", "borealis", "bid", 925, 4_800)] + [(kind, "aurora", "ask", cost, 40) for kind, cost in COST.items()]
    ways = [("exchange-round", ("plate", "aurora", 60), [("ore", "quarry", 120)], 13_000, "hauler", 33), ("fare-round", ("fare", "borealis", 30), [], 18_000, "freighter", 41)]
    places = [("aurora", "station"), ("borealis", "station"), ("foundry", "refinery"), ("quarry", "station"), ("kestrel", "station"), ("wrecks", "field"), ("ice-field", "field"),
              ("vega-dock", "station"), ("far-reach", "station"), ("treasury", "account")]
    pilots = sum(job["ships"] for job in JOBS.values()) + 1
    return {
        "format": "gaiap-policy/1", "entity": "lantern", "period": period, "pools": "place", "materiality": str(1000 * CR), "turnMs": str(WEEK), "reserve": str(RESERVE),
        "target": {"title": "Second Foundry", "price": str(GOAL)},
        "purposes": [{"id": key, "parent": None, "title": job["title"], "level": "standing", "aim": job["aim"],
                      "goals": [{"metric": "trips-escorted", "amount": "200"}] if key == "guard" else [], "revisions": []} for key, job in JOBS.items()],
        "places": [{"id": name, "parent": None, "kind": kind} for name, kind in places],
        "parties": [{"id": f"pilot-{pilot}", "kind": "member"} for pilot in range(1, pilots)]
        + [{"id": name, "kind": "independent"} for name in ("vega", "kestrel", "travellers")] + [{"id": "yard", "kind": "autonomous"}],
        "uses": [], "quotes": [{"item": item, "place": place, "side": side, "price": str(price), "depth": str(depth), "atMs": end} for item, place, side, price, depth in quotes],
        "ways": [{"id": name, "gives": spot(*gives), "needs": [spot(*need) for need in needs], "fees": str(fees), "ship": ship, "hoursMs": str(hours * HOUR), "most": None}
                 for name, gives, needs, fees, ship, hours in ways]}


def files():
    return {"faction/policy.json": json.dumps(policy(), indent=1) + "\n"}


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    (target / "policy.json").write_text(files()["faction/policy.json"])
    (target / "events.ndjson").write_text("".join(json.dumps(event, separators=(",", ":")) + "\n" for event in Week().write()))
