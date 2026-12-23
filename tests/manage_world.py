"""Invent one week of a small faction at random, and keep beside it what really happened."""

import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples" / "book"))

from say import asset, cash, good, into, line, till

HOUR, START = 3_600_000, 1_793_577_600_000
SHARED = "shared"
SERVING = {"build", "defend", "serve", "explore", "support"}
PRICES = {"hauler": 70_000, "miner": 40_000, "freighter": 120_000}


class Job:
    def __init__(self, aim):
        self.aim, self.goal, self.lost_goods, self.pilots, self.books, self.kept = aim, None, defaultdict(int), set(), 0, 0
        self.received, self.spent, self.lost, self.hours, self.reached = (defaultdict(int) for _ in range(5))
        self.once = 0


class World:
    def __init__(self, seed):
        self.roll = random.Random(seed)
        self.seed, self.events, self.first = seed, [], seed % 2
        self.jobs, self.ships, self.shelf = {}, {}, defaultdict(list)
        self.hands, self.bought = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
        self.trips, self.sold, self.used, self.crafts, self.claims, self.bids, self.old = {}, defaultdict(lambda: [0, 0]), defaultdict(lambda: defaultdict(int)), {}, [], [], set()
        self.cash, self.gap, self.aside, self.owns, self.eaten, self.began = 0, 0, 0, 0, defaultdict(lambda: defaultdict(int)), {}
        self.build()
        self.purse = sum(sum(job.spent.values()) for job in self.jobs.values()) + self.aside + self.few(20, 3_000) * 100
        self.quote()
        self.settle()

    few = lambda self, low, high: self.roll.randint(low, high)
    coin = lambda self, chance=0.5: self.roll.random() < chance
    job = lambda self, name, aim: self.jobs.setdefault(name, Job(aim))

    def tell(self, name, hour, kind, data, **at):
        when = str(START + int(hour * HOUR))
        self.events.append({"format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind, "effectiveMs": when, "observedMs": when,
                            "admittedMs": when, "revision": 1, "corrects": None, "evidence": [f"receipt-{name}"], "at": {key: value for key, value in at.items() if value}, "data": data})

    def pay(self, job, what, amount):
        self.cash -= amount
        self.jobs[job].spent[what] += amount

    def put(self, job, item, place, units, cost):
        row = next((row for row in self.shelf[item, place] if row[0] == job), None)
        if row is None:
            self.shelf[item, place].append([job, units, cost])
        else:
            row[1], row[2] = row[1] + units, row[2] + cost

    def take(self, job, item, place, units):
        rows, cost = self.shelf[item, place], 0
        held = sum(row[1] for row in rows)
        assert units <= held and (units == held or len(rows) == 1), (self.seed, item, units, rows)
        for row in rows:
            part = row[2] if units == held else (2 * row[2] * units + row[1]) // (2 * row[1])
            count = row[1] if units == held else units
            if row[0] != job:
                hand = self.hands[row[0], job, item, place]
                hand[0] += count
                hand[1] += part
            row[1], row[2], cost = row[1] - count, row[2] - part, cost + part
        self.shelf[item, place] = [row for row in rows if row[1]]
        self.used[item, place][job] += units
        self.old.discard((item, place))
        return cost

    def buy(self, name, hour, job, item, units, price):
        self.pay(job, item, units * price)
        self.put(job, item, "foundry", units, units * price)
        self.bought[item, "foundry"][0] += units
        self.bought[item, "foundry"][1] += units * price
        self.jobs[job].pilots.add(f"clerk-{job}")
        self.tell(name, hour, "buy", {"goods": [good(item, units, units * price)], "by": [cash()]}, place="foundry", purpose=job, party="kestrel", actor=f"clerk-{job}")

    def ship(self, kind, since=0, job=None):
        name = f"ship:{kind}-{len(self.ships) + 1}"
        self.ships[name] = {"kind": kind, "since": since or self.first, "until": 168, "here": True, "hours": defaultdict(int)}
        if job:
            self.pay(job, kind, PRICES[kind])
            self.jobs[job].kept += PRICES[kind]
            self.jobs[job].pilots.add(f"clerk-{job}")
            self.tell(f"buy-{name[5:]}", since, "buy", {"plant": [asset(name, PRICES[kind], item=kind, place="aurora")], "by": [cash()]}, place="aurora", purpose=job, party="yard", actor=f"clerk-{job}")
        return name

    def fly(self, job, ship, hour, hours, fuel, brings=None, sells=None, earns=None, lost=False):
        trip, own, home = f"{job}-{len(self.trips) + 1}", self.jobs[job], hour + hours
        at = {"lot": trip, "purpose": job, "actor": f"pilot-{ship[5:]}", "place": "foundry"}
        own.pilots.add(at["actor"])
        own.hours[ship] += hours
        self.ships[ship]["hours"][job] += hours
        said, load = {}, 0
        if sells:
            item, place, units, price = sells
            load, said = self.take(job, item, "foundry", units), {"goods": [good(item, units)], "from": {"place": "foundry"}}
        self.tell(f"{trip}-go", hour, "begin", {"as": "run", "with": ship, **said}, **at)
        if self.shelf["fuel", "foundry"] and sum(row[1] for row in self.shelf["fuel", "foundry"]) >= fuel:
            cost, self.eaten["fuel", "foundry"][job] = self.take(job, "fuel", "foundry", fuel), self.eaten["fuel", "foundry"][job] + fuel
            self.tell(f"{trip}-fuel", hour, "use", {"goods": [good("fuel", fuel)], "from": {"place": "foundry"}, "into": [into(trip, "fuel")]}, **at)
        else:
            self.pay(job, "fuel", cost := fuel * 500)
            self.tell(f"{trip}-fuel", hour, "spend", {"by": [cash(cost)], "into": [into(trip, "fuel")]}, party="yard", **at)
        if lost:
            price = self.ships[ship].pop("price", PRICES[self.ships[ship]["kind"]])
            self.ships[ship].update(here=False, until=home)
            self.tell(f"{trip}-lost", home, "lose", {"cause": "raid", "plant": [asset(ship)], **({"goods": [good(sells[0], units)], "from": {"lot": trip}} if sells else {})}, **{**at, "place": "aurora"})
            own.lost["raid"] += price + load
            own.lost_goods[self.ships[ship]["kind"]] += 1
            if sells:
                own.lost_goods[item] += units
                self.used[item, "foundry"][job] -= units
            own.books, own.kept = own.books - cost - price - load, own.kept + load
            self.tell(f"{trip}-end", home, "close", {"into": [line("kind")]}, **at)
        elif sells and not price:
            self.put(job, item, place, units, load + cost)
            self.tell(f"{trip}-land", home, "yield", {"how": "landed", "goods": [good(item, units)], "to": {"place": place}, "final": True}, **{**at, "place": place})
        elif brings:
            item, units = brings
            self.put(job, item, "foundry", units, cost)
            self.tell(f"{trip}-home", home, "yield", {"how": "mined", "goods": [good(item, units)], "to": {"place": "foundry"}, "final": True}, **at)
        elif sells:
            self.cash += units * price
            own.received[item] += units * price
            own.books += units * price - load - cost
            self.sold[item, place][0] += units
            self.sold[item, place][1] += units * price
            self.used[item, place][job] += units
            self.tell(f"{trip}-land", home, "yield", {"how": "landed", "goods": [good(item, units)], "to": {"place": place}, "final": True}, **{**at, "place": place})
            self.tell(f"{trip}-sale", home, "sell", {"goods": [good(item, units, units * price)], "by": [cash()], "from": {"place": place}}, **{**at, "place": place, "party": "vega"})
        else:
            own.books -= cost
            if earns:
                self.cash += earns
                own.received["fares"] += earns
                own.books += earns
                self.tell(f"{trip}-fare", home, "earn", {"services": [line("fares", earns)], "by": [cash()]}, party="travellers", **{**at, "place": "aurora"})
                if earns % 3 == 0:
                    self.cash += earns // 3
                    own.received["prize"] += earns // 3
                    own.books += earns // 3
                    own.once += earns // 3
                    self.tell(f"{trip}-prize", home, "earn", {"services": [line("grant:prize", earns // 3)], "by": [cash()]}, party="travellers", **{**at, "place": "aurora"})
            self.tell(f"{trip}-end", home, "close", {"into": [line("kind")]}, **at)
        self.trips[trip] = {"job": job, "ship": ship, "hours": hours}
        self.tell(f"{trip}-hours", home, "work", {"time": [{"as": self.roll.choice(["work", "travel", "wait"]), "amount": str(hours * HOUR), "lot": ship}, {"as": "idle", "amount": str(HOUR), "lot": ship}]}, lot=trip, purpose=job, actor=at["actor"])

    def smelt(self, day, hour, fee):
        ore = sum(row[1] for row in self.shelf["ore", "foundry"]) // 2 * 2
        if not ore:
            return
        name, at = f"smelt-{day}", {"lot": f"smelt-{day}", "place": "foundry", "purpose": "smelt", "actor": "clerk-smelt"}
        cost, plates, self.eaten["ore", "foundry"]["smelt"] = self.take("smelt", "ore", "foundry", ore), ore // 2, self.eaten["ore", "foundry"]["smelt"] + ore
        self.jobs["smelt"].pilots.add("clerk-smelt")
        self.pay("smelt", "fees", fee * plates)
        self.tell(f"{name}-go", hour, "begin", {"as": "job", "goods": [good("ore", ore)], "makes": [good("plate", plates)], "recipe": "plate-from-ore"}, **at)
        self.tell(f"{name}-fee", hour, "spend", {"by": [cash(fee * plates)], "into": [into(name, "fee")]}, party="yard", **at)
        self.tell(f"{name}-done", hour + 1, "yield", {"used": [good("ore", ore)], "goods": [good("plate", plates)], "final": True}, **at)
        self.put("smelt", "plate", "foundry", plates, cost + fee * plates)
        row = self.crafts.setdefault(("plate", "foundry", "smelt"), {"count": 0, "units": 0, "ore": 0, "fees": 0, "cost": 0})
        for key, value in {"count": 1, "units": plates, "ore": ore, "fees": fee * plates, "cost": cost + fee * plates}.items():
            row[key] += value

    def build(self):
        opening = []
        kinds = self.roll.sample(sorted(PRICES), self.few(1, 3))
        crew = lambda many, kind=None: [self.ship(kind or self.roll.choice(kinds)) for _ in range(many)]
        mines = {f"mine-{n}": (crew(self.few(1, 3)), self.few(4, 20), self.few(5, 30) * 2) for n in range(1, self.few(1, 3))}
        sellers = {f"sell-{n}": (crew(self.few(1, 2)), self.few(4, 24), self.roll.choice(["aurora", "borealis"]), self.few(700, 1_600)) for n in range(1, self.few(2, 3))}
        fares, guards, outer = (crew(self.few(1, most)) if self.coin(chance) else [] for most, chance in ((3, 0.5), (2, 0.5), (3, 0.6)))
        crew(self.few(0, 4))
        store = self.coin()
        for name, aim in [*((name, "make") for name in (*mines, "smelt")), *((name, "earn") for name in sellers), *([("fuel-store", "support")] if store else [])]:
            self.job(name, aim)
        if self.coin(0.4):
            self.put(SHARED, "ore", "foundry", old := self.few(5, 60) * 2, cost := old * self.few(50, 300))
            opening.append(good("ore", old, cost, place="foundry"))
        if self.coin(0.5):
            self.put(SHARED, "relic", "borealis", old := self.few(5, 40), cost := old * self.few(100, 900))
            opening.append(good("relic", old, cost, place="borealis"))
        if not store and self.coin():
            self.put(SHARED, "fuel", "foundry", old := self.few(5, 60) * 10, cost := old * 500)
            opening.append(good("fuel", old, cost, place="foundry"))
        self.old, self.began = set() if self.first else set(self.shelf), {spot: rows[0][1] for spot, rows in self.shelf.items()}
        self.opened = {"balances": [], **({"goods": opening} if opening else {}), "plant": [asset(name, PRICES[row["kind"]], item=row["kind"], place="foundry") for name, row in self.ships.items()]}
        if self.coin(0.4):
            self.claims.append(self.few(2, 40) * 1_000)
            self.opened["balances"].append({"as": "receivable", "lot": "claim-1", "party": "insurer", "amount": str(self.claims[0]), "dueMs": str(START + 24 * HOUR)})
        self.tell("start", self.first, "open", self.opened)
        if self.coin(0.4):
            self.bids.append(self.few(2, 30) * 1_000)
            self.aside += self.bids[0]
            self.tell("bid-1", 2, "begin", {"as": "bid", "cash": [till(self.bids[0])]}, lot="bid-1", place="foundry", purpose="smelt", actor="clerk-smelt")
            self.jobs["smelt"].pilots.add("clerk-smelt")
        fee, ore_price = self.few(20, 150), self.few(100, 300)
        for day in range(self.few(1, 4)):
            hour = 1 + 40 * day
            if store:
                self.buy(f"fuel-{day}", hour, "fuel-store", "fuel", self.few(200, 400), 500)
            for name, (ships, hours, units) in mines.items():
                for ship in ships:
                    if self.coin(0.85):
                        self.fly(name, ship, hour, hours, hours, brings=("ore", units))
            if self.coin(0.6):
                self.buy(f"ore-{day}", hour, "smelt", "ore", self.few(5, 40) * 2, ore_price)
            if self.coin(0.3):
                self.job("trade", "earn")
                self.buy(f"more-{day}", hour, "trade", "ore", self.few(5, 40) * 2, self.few(100, 300))
            self.smelt(day, hour + 21, fee)
            left = sum(row[1] for row in self.shelf["plate", "foundry"])
            for name, (ships, hours, place, price) in sellers.items():
                for ship in ships:
                    units, delay = min(left, self.few(5, 60)), int(ship.split("-")[1]) / 60
                    if units and self.ships[ship]["here"] and self.coin(0.9):
                        left -= units
                        self.fly(name, ship, hour + 22.1 + delay, hours * 2 // 3 + 1, hours, sells=("plate", place, units, price), lost=self.coin(0.05))
            for name, ships, aim, longest, earns, risk in (("fares", fares, "earn", 30, (2_000, 90_000), 0.08), ("guard", guards, "defend", 30, None, 0.05), ("outer", outer, "earn", 35, (500, 5_000), 0.12)):
                for ship in ships:
                    if self.ships[ship]["here"]:
                        self.job(name, aim).reached["trips"] += 1
                        self.fly(name, ship, hour, hours := self.few(5, longest), hours, earns=earns and self.few(*earns), lost=self.coin(risk))
        units, (name, (ships, _, place, _)) = min(self.few(1, 60), sum(row[1] for row in self.shelf["plate", "foundry"])), self.roll.choice(sorted(sellers.items()))
        if units and self.ships[ships[0]]["here"] and self.coin():
            self.fly(name, ships[0], 162, 3, 3, sells=("plate", place, units, 0))
        if self.coin(0.4):
            self.job("fleet", "build")
            for _ in range(self.few(1, 2)):
                self.ship(self.roll.choice(kinds), since=self.few(100, 160), job="fleet")
        for name, job in self.jobs.items():
            if job.reached and self.coin(0.6):
                job.goal = self.few(1, 2 * job.reached["trips"])
            if job.reached and self.coin(0.2):
                job.reached.clear()
            if job.reached:
                self.tell(f"{name}-reached", 166, "achieve", {"results": [{"metric": metric, "amount": str(count)} for metric, count in job.reached.items()]}, purpose=name, actor=f"clerk-{name}")
                job.pilots.add(f"clerk-{name}")

    def settle(self):
        self.gap = self.roll.choice([0, 0, -1, 1]) * self.few(1, 1_900) * (1 - self.first)
        self.opened["balances"].append(cash(self.purse))
        self.owns = sum(int(row["amount"]) for rows in self.opened.values() for row in rows)
        self.tell("count", 168, "count", {"cash": [till(self.purse + self.cash - self.aside + self.gap)]}, actor="pilot-1")

    def quote(self):
        roll, few = self.roll, self.few
        self.quotes, self.ways = [], []
        self.quotes += [(item, "foundry", "ask", few(low, high), few(1, deep // 2) * 2) for item, low, high, deep in (("ore", 100, 400, 400), ("plate", 300, 900, 200)) for _ in range(few(0, 2))]
        self.quotes += [("fuel", "foundry", "ask", 500, 100_000)] if self.seed % 10 else []
        self.quotes += [(kind, "aurora", "ask", price, 5) for kind, price in PRICES.items() if self.coin(0.7)]
        self.quotes += [("plate", place, "bid", few(600, 1_800), few(5, 150) * 2) for place in ("aurora", "borealis") for _ in range(few(0, 2))]
        self.quotes += [("relic", place, "bid", few(100, 900), few(1, 60)) for place in ("aurora", "borealis") if self.coin()]
        self.quotes += [(item, "foundry", "sold", few(low, high), few(5, 200) * 2) for item, low, high in (("ore", 80, 300), ("plate", 300, 900)) if self.coin()]
        way = lambda name, gives, needs, fees, ship, hours, most=None: self.ways.append({"id": name, "gives": gives, "needs": needs, "fees": fees, "ship": ship, "hours": hours, "most": most})
        if self.coin(0.8):
            hours = few(4, 20)
            way("mine-ore", ("ore", "foundry", 2 * few(4, 20)), [("fuel", "foundry", hours)], 0, roll.choice(sorted(PRICES)), hours, 2 * few(5, 200) if self.coin(0.3) else None)
        if self.coin(0.8):
            way("make-plate", ("plate", "foundry", 1), [("ore", "foundry", 2)], few(20, 150), None, 0)
        for place in ("aurora", "borealis"):
            if self.coin(0.8):
                hours, units = few(4, 24), 2 * few(3, 20)
                way(f"carry-to-{place}", ("plate", place, units), [("plate", "foundry", units), ("fuel", "foundry", hours)], 0, roll.choice(sorted(PRICES)), hours)
        if self.coin():
            way("carry-relics", ("relic", "aurora", units := few(5, 40)), [("relic", "borealis", units), ("fuel", "foundry", hours := few(4, 24))], 0, roll.choice(sorted(PRICES)), hours)
        self.reserve, self.materiality = few(0, 2_000) * 100, roll.choice([0, 1_000, 5_000])
        self.turn = roll.choice([168, 168, 84, 24])

    def policy(self):
        end, ms = str(START + 168 * HOUR), lambda hours: str(hours * HOUR)
        spot = lambda row: {"item": row[0], "place": row[1], "units": str(row[2])}
        return {
            "format": "gaiap-policy/1", "entity": "lantern", "period": {"fromMs": str(START), "toMs": end, "knownByMs": end}, "pools": "place", "materiality": str(self.materiality),
            "turnMs": ms(self.turn), "reserve": str(self.reserve),
            "purposes": [{"id": name, "parent": None, "title": name.replace("-", " ").capitalize(), "level": "standing", "aim": job.aim, "goals": [{"metric": "trips", "amount": str(job.goal)}] if job.goal else [], "revisions": []} for name, job in self.jobs.items()],
            "places": [{"id": name, "parent": None, "kind": kind} for name, kind in (("aurora", "station"), ("borealis", "station"), ("foundry", "refinery"), ("treasury", "account"))],
            "parties": [{"id": name, "kind": "member"} for name in sorted({event["at"]["actor"] for event in self.events if "actor" in event["at"]})]
            + [{"id": name, "kind": "independent"} for name in ("vega", "kestrel", "travellers", "insurer")] + [{"id": "yard", "kind": "autonomous"}], "uses": [],
            "quotes": [{"item": item, "place": place, "side": side, "price": str(price), "depth": str(depth), "atMs": end} for item, place, side, price, depth in self.quotes],
            "ways": [{"id": way["id"], "gives": spot(way["gives"]), "needs": [spot(row) for row in way["needs"]], "fees": str(way["fees"]), "ship": way["ship"], "hoursMs": ms(way["hours"]),
                      "most": None if way["most"] is None else str(way["most"])} for way in self.ways]}
