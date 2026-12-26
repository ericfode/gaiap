"""Work out the jobs, the hand-overs, the usual hours, the levers and the plan of an invented faction a second time."""

import copy
import itertools
import math
from collections import defaultdict
from fractions import Fraction

from manage_world import HOUR, PRICES, SERVING, SHARED

HAIRCUT, WHOLE = 2_000, 10_000
whole = lambda value: None if value is None else int(value)
each_of = lambda kinds, ship: kinds[ship]["each"] if ship in kinds else 168
nearest = lambda value: (-1 if value < 0 else 1) * math.floor(abs(Fraction(value)) + Fraction(1, 2))


def split(total, weights):
    whole, done, out = sum(weights), 0, []
    for ran in itertools.accumulate(weights):
        up = nearest(Fraction(abs(total) * ran, whole)) if whole else 0
        out.append((up - done) if total >= 0 else done - up)
        done = up
    return out


def load(uses, chain, count):
    for source, item, place, units, amount, ship, hours in chain if count else ():
        row = uses[source, item, place, ship]
        row[:] = row[0] + units * count, row[1] + amount * count, row[2] + hours * count


class Market:
    def __init__(self, world, pace=None, outside=False):
        self.asks = [row for row in world.quotes if row[2] == "ask"]
        self.ways = [way for way in world.ways if not outside or any(need[0] == way["gives"][0] and need[1] != way["gives"][1] for need in way["needs"])]
        self.pace = pace or {}
        self.bids = [row for row in world.quotes if row[2] == "bid"]
        self.sold = {(item, place): [price * depth, depth] for item, place, side, price, depth in world.quotes if side == "sold"}
        for spot, (units, amount) in world.sold.items():
            self.sold[spot] = [there + more for there, more in zip(self.sold.get(spot, (0, 0)), (amount, units))]

    def tiers(self, item, place):
        out = [(Fraction(price), depth, [("ask", item, place, Fraction(1), Fraction(price), None, Fraction(0))]) for what, where, _, price, depth in self.asks if (what, where) == (item, place)]
        for way in [way for way in self.ways if way["gives"][:2] == (item, place)]:
            gives = way["gives"][2]
            chains = [(Fraction(way["fees"]), Fraction(way["most"], gives) if way["most"] else math.inf, [])]
            for what, where, count in way["needs"]:
                chains = [(cost + each * count, min(runs, Fraction(units, count) if units != math.inf else units), uses + [(*use[:3], use[3] * count, use[4] * count, use[5], use[6] * count) for use in chain])
                          for cost, runs, uses in chains for each, units, chain in self.tiers(what, where)]
            hourly = self.pace.get(way["ship"], 0) * way["hours"]
            for cost, runs, uses in chains:
                own = (way["id"], item, place, Fraction(gives), Fraction(way["fees"]), way["ship"], Fraction(way["hours"]))
                out.append(((cost + hourly) / gives, runs * gives, [(*use[:3], use[3] / gives, use[4] / gives, use[5], use[6] / gives) for use in [*uses, own]]))
        return sorted(out, key=lambda row: row[0])

    def fill(self, item, place, units, below=math.inf):
        cost, left, uses = Fraction(0), units, defaultdict(lambda: [Fraction(0)] * 3)
        for each, most, chain in self.tiers(item, place):
            count = min(left, most) if each < below else 0
            cost, left = cost + each * count, left - count
            load(uses, chain, count)
        return math.ceil(cost), left, uses

    own = lambda self, item, place, units: (row := self.fill(item, place, units))[1] == 0 and any(key[:2] != ("ask", item) for key in row[2])

    def without(self, uses):
        used, left = defaultdict(int), copy.copy(self)
        for (source, item, place, _), row in uses.items():
            used[source, item, place] += math.ceil(row[0])
        left.asks, left.ways = [], [{**way, "most": way["most"] and way["most"] - used[way["id"], *way["gives"][:2]]} for way in self.ways]
        for item, place, side, price, depth in sorted(self.asks, key=lambda row: row[3]):
            gone = min(depth, used["ask", item, place])
            used["ask", item, place] -= gone
            left.asks.append((item, place, side, price, depth - gone))
        return left

    def buyers(self, item, place):
        rows = [(Fraction(price), "bid", depth) for what, where, _, price, depth in self.bids if (what, where) == (item, place)]
        amount, count = self.sold.get((item, place), (0, 0))
        return sorted(rows + ([(Fraction(amount * (WHOLE - HAIRCUT), count * WHOLE), "sold", count)] if count else []), key=lambda row: (-row[0], row[1]))

    def paid(self, item, place, units):
        out, each = [], None
        for each, source, depth in self.buyers(item, place):
            count = min(units, depth)
            units -= count
            if count:
                out.append((source, count, math.floor(each * count)))
        return out, units, each

    def brings(self, item, place, units):
        steps, rest, least = self.paid(item, place, units)
        cost, short, _ = self.fill(item, place, rest)
        most = cost if least is None else min(cost, math.floor(least * (rest - short)))
        return sum(step[2] for step in steps) + most, short

    def pile(self, item, place, units):
        pile = copy.copy(self)
        pile.asks = [(item, place, "ask", 0, units), *(row for row in self.asks if row[0] != item)]
        pile.ways = [way for way in self.ways if way["gives"][0] != item or item in (need[0] for need in way["needs"])]
        return pile

    def best(self, item, place, units, remaining=None):
        (steps, rest, _), (whole, short), pile = self.paid(item, place, units), self.brings(item, place, units), self.pile(item, place, units)
        steps += [("gets", rest - short, whole - sum(step[2] for step in steps))] if rest > short else []
        shops, sales, uses = [(Fraction(amount, count), 0, source, place, count, []) for source, count, amount in steps], [], defaultdict(lambda: [Fraction(0)] * 3)
        places = {way["gives"][1] for way in pile.ways if way["gives"][0] == item}
        if remaining is not None:
            open_market = copy.copy(self)
            open_market.bids = [(what, there, "bid", price, count) for (what, there, price), count in remaining.items() if count]
            places.update(there for what, there, *_ in (*remaining, *self.sold) if what == item)
        for there in sorted(places - {place}):
            cost, room, chain = next(iter(pile.tiers(item, there)), (0, 0, []))
            route = [use for use in chain if use[:3] != ("ask", item, place)]
            buyers = self.buyers(item, there)
            trial = open_market.buyers(item, there) if remaining is not None else []
            gap = min(units, sum(depth for _, _, depth in trial)) > room
            left = units
            for each, source, depth in (trial if gap else buyers):
                count = min(left, depth)
                carried = min(count, room)
                if carried:
                    shops.append((each, cost, source, there, carried, route))
                if gap and count > carried:
                    shops.append((each, 0, "pickup", there, count - carried, []))
                left, room = left - count, room - carried
        for each, cost, source, there, depth, chain in sorted(shops, key=lambda row: row[1] - row[0]):
            count = min(units, depth) if each > cost else 0
            units -= count
            sales += [(source, there, each, count)] if count else []
            load(uses, chain, count)
        return sales, uses, units


class Twin:
    def __init__(self, world, wrong=()):
        self.world, self.wrong = world, wrong
        self.scale = Fraction(world.turn, 168)
        self.free, self.outside = Market(world), Market(world, outside=True)
        self.jobs()
        self.levers()

    def price(self, item, place, units, cost):
        if "cost" in self.wrong:
            return cost, "cost", 0
        bought, short, uses = self.outside.fill(item, place, units)
        steps, rest, _ = self.free.paid(item, place, short)
        made, blind, _ = self.free.without(uses).fill(item, place, rest)
        made = min([made, *(step[2] * (rest - blind) // step[1] for step in steps[-1:])])
        names = [name for name, count in (("outside", units - short), ("brings", short - rest), ("gets", rest - blind), ("cost", blind)) if count]
        guess = nearest(Fraction(cost * blind, units))
        return bought + sum(step[2] for step in steps) + made + guess, names[0] if len(names) == 1 else "mixed", guess

    def jobs(self):
        world, spots = self.world, defaultdict(list)
        for hand, (units, cost) in sorted(world.hands.items()):
            spots[hand[2:]].append((hand, units, cost))
        self.hands, self.result, self.blind = {}, {name: job.books for name, job in world.jobs.items()}, defaultdict(int)
        self.result.setdefault(SHARED, 0)
        for (item, place), rows in spots.items():
            price, source, self.blind[item, place] = self.price(item, place, sum(row[1] for row in rows), sum(row[2] for row in rows))
            for (hand, units, cost), amount in zip(rows, split(price, [row[1] for row in rows])):
                self.hands[hand] = (units, cost, amount, source)
        self.used, takers, holds = {}, defaultdict(list), defaultdict(int)
        for hand in sorted(self.hands):
            takers[hand[1], hand[2]].append(hand)
        for (item, _), lots in world.shelf.items():
            for name, units, _ in lots:
                holds[name, item] += units if "held" not in self.wrong else 0
        for (item, _, name), row in world.crafts.items():
            holds[name, "ore"] += split(row["ore"], [(there := min(holds[name, item], row["units"])), row["units"] - there])[0] if "inside" not in self.wrong else 0
        for taker, rows in takers.items():
            weights = [self.hands[hand][0] for hand in rows]
            for hand, kept in zip(rows, split(min(holds[taker], sum(weights)), weights)):
                units, cost, amount, source = self.hands[hand]
                self.used[hand] = units - kept, split(amount, [units - kept, kept])[0]
                price = self.used[hand][1] + split(cost, [kept, units - kept])[0]
                self.hands[hand] = (units, cost, price, source)
                self.result[hand[0]] += price - cost
                self.result[hand[1]] -= price - cost
        fleet, sums, crews = world.ships, defaultdict(int), defaultdict(list)
        self.crew = {name: defaultdict(lambda: [0, 0]) for name in world.jobs}
        for name, job in sorted(world.jobs.items()):
            for ship, hours in job.hours.items():
                row = self.crew[name][fleet[ship]["kind"]]
                row[0], row[1] = row[0] + 1, row[1] + hours
            kinds = sorted(self.crew[name].items())
            for (kind, (_, hours)), part in zip(kinds, split((self.result[name] if "books" not in self.wrong else job.books) - (0 if "once" in self.wrong else job.once), [row[1][1] for row in kinds])):
                sums[kind] += part
                crews[kind].append((name, hours))
        self.usual, self.kinds = defaultdict(int), {}
        for kind, rows in crews.items():
            for (name, _), part in zip(rows, split(sums[kind], [row[1] for row in rows])):
                self.usual[name] += part
            worked = sorted(sum(ship["hours"].values()) for ship in fleet.values() if ship["kind"] == kind and ship["hours"])
            self.kinds[kind] = {"ships": len(worked), "hours": sum(worked), "of": sum(int(ship["until"] * HOUR) - ship["since"] * HOUR for ship in fleet.values() if ship["kind"] == kind), "result": sums[kind], "each": worked[len(worked) // 2]}
        self.pace = {kind: max(0, nearest(Fraction(row["result"], row["hours"]))) for kind, row in self.kinds.items()}
        self.above = {name: self.result[name] - self.usual[name] for name in world.jobs if world.jobs[name].hours}

    def judged(self, name):
        job, result, hours = self.world.jobs[name], self.result[name], sum(self.world.jobs[name].hours.values())
        gave, took = (sum(row[2] for hand, row in self.hands.items() if hand[end] == name) for end in (0, 1))
        received, spent, lost = (sum(getattr(job, word).values()) for word in ("received", "spent", "lost"))
        done, cost = job.reached.get("trips"), spent + took + lost if job.aim == "build" else received + gave - result
        goals = [("trips", job.goal, done, nearest(Fraction(cost, done)) if done else None)] if job.goal or done else []
        if job.aim in SERVING and result <= 0 and (hours or received or gave or spent or took or done):
            return goals, "serves", "no-plan" if not job.goal else "as-planned" if (done or 0) >= job.goal else "goal-missed" if done else "no-record"
        if result == 0 and not (hours or received or gave):
            return goals, "quiet", "nothing-yet"
        return goals, *(("costs", "more-than-it-earns") if result < 0 else ("earns", "no-ships" if not hours else "below-usual" if self.above[name] < 0 else "above-usual"))

    kept = lambda self, name: self.world.jobs[name].kept + sum(own[2] for rows in self.world.shelf.values() for own in rows if own[0] == name)
    spared = lambda self, name: all(row[3] == "outside" for hand, row in self.hands.items() if hand[0] == name)
    best = lambda self: max(sum(row[1] for row in self.fill(order).values()) for order in itertools.permutations(self.rows))

    def levers(self):
        world = self.world
        self.rows, self.stops, self.room = {}, [], defaultdict(int)
        for item, place, side, price, depth in world.quotes:
            self.room[{"bid": ("bid", item, place, price), "ask": ("ask", item, place)}.get(side)] += depth
        self.room |= {("way", way["id"]): way["most"] or math.inf for way in world.ways} | {("craft", name): 1 for _, _, name in world.crafts}
        for ship in world.ships.values():
            if ship["here"]:
                self.room["ships", ship["kind"], max(ship["hours"], key=ship["hours"].get) if ship["hours"] else ""] += 1
        self.purse = world.purse + world.cash + world.gap - world.aside
        self.room["credits"] = self.purse
        higher = lambda item, place, price: sum(row[4] for row in world.quotes if row[:3] == (item, place, "bid") and row[3] > price)
        self.bids = {key[1:]: depth - min(depth, max(0, sum(row[1] for row in world.shelf[key[1:3]]) - higher(*key[1:]))) for key, depth in list(self.room.items()) if key and key[0] == "bid"}
        self.routes, self.pending = set(), set()
        self.craft()
        for name in reversed(sorted(world.jobs, key=lambda name: (-self.result[name], name))):
            if name not in self.pending:
                self.stop(name)
        for bid, depth in self.bids.items():
            self.open(*bid, depth)
        for (item, place), (units, amount) in world.bought.items():
            self.make(item, place, units, amount)
        self.once()

    def push(self, name, adds, units=1, uses=(), **rest):
        if adds > self.world.materiality:
            wants = defaultdict(int)
            for key, count in uses:
                wants[key] += count
            self.rows[name] = {"adds": adds, "units": units, "uses": {key: count for key, count in wants.items() if count}, "credits": 0, "after": [], "crew": {}, "buy": 0, "again": True, **rest}
        return adds > self.world.materiality

    def stop(self, name):
        job, result = self.world.jobs[name], self.result[name]
        if job.aim in SERVING or result + sum(job.lost.values()) >= 0 or not self.spared(name):
            return
        unsold = sum(price - min(price, sum(step[2] for step in self.free.paid(*hand[2:], units)[0])) for hand, (units, price) in self.used.items() if hand[1] == name)
        wants = [(("craft", name), 1)] if name == "smelt" and self.world.crafts else []
        for hand, (units, *_) in self.hands.items():
            wants += self.drained(self.outside.fill(*hand[2:], units)[2]) if hand[0] == name else []
        self.stops += [name] if self.push(f"stop {name}", nearest((-result - unsold) * self.scale), uses=wants) else []

    def craft(self):
        for (item, place, name), row in self.world.crafts.items():
            brings, short = self.free.brings(item, place, row["units"])
            parts, lack = self.free.brings("ore", "foundry", row["ore"])
            bought, none, _ = self.outside.fill(item, place, row["units"])
            self.adds = None if short or lack else brings - parts - row["fees"]
            self.saves = None if none else bought - row["cost"]
            stays = row["units"] if "craft" in self.wrong else min(row["units"], sum(lot[1] for lot in self.world.shelf[item, place]))
            (buys, nobody, uses), (sales, costs, unsold) = self.outside.fill(item, place, row["units"] - stays), self.free.best(item, place, stays)
            sells = sum(each * count for _, _, each, count in sales) - sum(cost[1] for cost in costs.values())
            if not nobody and not unsold:
                took = max(row["cost"], 0 if lack else parts + row["fees"])
                if stays and "delivery" not in self.wrong and nearest((took - buys - sells) * self.scale) > self.world.materiality:
                    offered, travel, _ = self.free.best(item, place, stays, self.bids)
                    ceiling = sum(each * count for _, _, each, count in offered) - sum(cost[1] for cost in travel.values())
                    pickups = {(item, place, there) for source, there, _, count in offered if count and source == "pickup"}
                    if pickups and nearest((took - buys - ceiling) * self.scale) <= self.world.materiality:
                        self.routes.update(pickups)
                        self.pending.add(name)
                        continue
                self.push(f"{'buy' if stays < row['units'] else 'stop making'} {item} {place} {name} plate-from-ore", nearest((took - buys - sells) * self.scale), uses=[(("craft", name), 1), *self.drained(uses)])

    drained = lambda self, uses: [(key, nearest(count * self.scale)) for (*use, _), (count, amount, _) in uses.items() if amount and (key := use_key(*use, self.world))]

    def open(self, item, place, price, depth):
        full = Market(self.world, self.pace)
        market = next((market for market in (full, self.free) if market.tiers(item, place) and market.tiers(item, place)[0][0] < price), None)
        if market is None or not depth:
            return
        units = depth - market.fill(item, place, depth, price)[1]
        self.send("open", f"{item} {place} at {price // 100}.{price % 100:02}", units, price * units, market.fill(item, place, units)[2], [(("bid", item, place, price), units)], lasts=max(depth // 2, nearest(self.free.sold.get((item, place), (0, 0))[1] * self.scale)))

    def make(self, item, place, units, amount):
        count = nearest(units * self.scale)
        if count and self.free.own(item, place, count):
            self.send("make", f"{item} {place}", count, Fraction(amount * count, units), self.free.fill(item, place, count)[2], [])

    def waits(self, hold):
        world, guess, gives = self.world, copy.copy(self.free), {way["gives"][:2] for way in self.world.ways}
        dear = {(hold["item"], hold["place"])} - gives if hold and hold["side"] == "ask" else set()
        wanted = {need[:2] for way in world.ways for need in way["needs"]} | {bid[:2] for bid in self.bids if bid[:2] in world.sold or bid[0] in {item for item, *_ in (*gives, *world.crafts)}}
        lacks = wanted - gives - {row[:2] for row in world.quotes if row[2] == "ask"} - {(item, there) for item, _, there in self.routes} | dear
        guess.asks = guess.asks + [(*spot, "ask", 1, math.inf) for spot in lacks]
        rows = [(price * units, item, place, units) for (item, place, price), depth in self.bids.items() if all(row[0] >= price for row in self.free.tiers(item, place)[:1]) for units in [depth - guess.fill(item, place, depth, price)[1]]]
        rows += [(amount, item, place, units) for (item, place), (units, amount) in world.bought.items() if (guess.own(item, place, units) or (item, place) in dear) and not self.free.own(item, place, units)]
        for amount, item, place, units in rows:
            cost, _, uses = guess.fill(item, place, units)
            for spot in {key[1:3] for key in uses} & lacks:
                self.blind[spot] += amount - cost

    def send(self, kind, name, units, brings, uses, wants, again=True, lasts=math.inf):
        need, left = {}, defaultdict(int)
        for (_, _, _, ship, *_), row in uses.items():
            if ship:
                need[ship] = need.get(ship, 0) + row[2]
        need = {ship: max(1, nearest(hours / (each_of(self.kinds, ship) * self.scale))) for ship, hours in need.items()}
        spots = lambda ship: [("ships", ship, ""), *(("ships", ship, job) for job in self.stops)]
        fits = min((math.floor(Fraction(units * min(count, sum(self.room[key] for key in spots(ship))), count)) for ship, count in need.items()), default=units)
        costs = sum(row[1] for row in uses.values())
        rows = [(key, row[0]) for key, row in ((use_key(source, item, place, self.world), row) for (source, item, place, _), row in uses.items()) if key]

        def lever(label, count, crew, move=None):
            part = Fraction(count, units)
            taken, after, buy = [], [], {}
            for ship, ships in crew.items():
                for key in spots(ship) if move is None else [("ships", ship, move)]:
                    some = min(ships, self.room[key] - left[key])
                    if some > 0:
                        ships -= some
                        taken.append((key, some))
                        if move is None:
                            left[key] += some
                            after += [f"stop {key[2]}"] if key[2] else []
                buy.update({ship: ships} if ships else {})
            earned, more, given = 0, Fraction(0), defaultdict(int)
            if move:
                own, worked = self.world.jobs[move], sum(self.world.jobs[move].hours.values())
                rate = min(sum(row[2] for row in uses.values()) * part / worked, self.scale)
                earned = (self.result[move] + ("lost" not in self.wrong and sum(own.lost.values()))) * rate
                for hand, row in self.hands.items():
                    given[hand[2:]] += row[0] if hand[0] == move else 0
                for spot, held in given.items():
                    cost, _, bought = self.outside.fill(*spot, nearest(held * rate))
                    more += cost
                    taken += [(use_key(*use[:3], self.world), row[0]) for use, row in bought.items() if use_key(*use[:3], self.world)]
                more = max(0, more - max(0, sum(own.spent.values()) - self.kept(move)) * rate)
            first = nearest(more) + (0 if kind == "make" else nearest(costs * part))
            offered = {row[0] for row in self.world.quotes if row[2] == "ask"}
            once = sum(PRICES[ship] * ships for ship, ships in buy.items()) if set(buy) <= offered else None
            wanted = [*taken, *((key, nearest(count_ * part)) for key, count_ in [*wants, *rows]), *([("credits", first)] if first > 0 else [])]
            self.push(label, nearest((brings - costs) * part - earned), count, wanted, credits=first, after=after, crew={key: some for key, some in taken if key[0] == "ships"}, buy=sum(buy.values()), once=once, again=again and count <= lasts)

        if fits:
            lever(f"{kind} {name}", fits, {ship: math.ceil(Fraction(count * fits, units)) for ship, count in need.items()})
        if fits < units and again and units <= lasts:
            lever(f"{kind} {name} with new ships", units - fits, {ship: count - math.ceil(Fraction(count * fits, units)) for ship, count in need.items()})
        if len(need) == 1:
            (ship, count), = need.items()
            from_ = min((job for job in self.above if self.world.jobs[job].aim not in SERVING and self.spared(job) and job not in self.stops and self.room["ships", ship, job]), key=lambda job: (self.above[job], job), default=None)
            if from_:
                ships = min(count, self.room["ships", ship, from_])
                some = units * ships // count
                if some:
                    lever(f"move {from_} to {kind} {name}", some, {ship: ships}, from_)

    def once(self):
        for (item, place), rows in self.world.shelf.items():
            units = sum(row[1] for row in rows)
            if units and (item, place) in self.world.old:
                sales, uses, _ = self.free.best(item, place, units)
                sales = [row for row in sales if row[0] != "gets"]
                if sales:
                    self.send("sell", f"{item} {place}", sum(row[3] for row in sales), sum(row[2] * row[3] for row in sales), uses, [(("bid", item, there, each), count) for source, there, each, count in sales if source == "bid"], False)
                elif "stock" not in self.wrong:
                    offered, travel, _ = self.free.best(item, place, units, self.bids)
                    ceiling = sum(each * count for source, _, each, count in offered if source != "gets") - sum(cost[1] for cost in travel.values())
                    if ceiling > self.world.materiality:
                        self.routes.update((item, place, there) for source, there, _, count in offered if count and source == "pickup")
        for name, amount in [("collect claim-1 from insurer", amount) for amount in self.world.claims] + [("free bid-1", amount) for amount in self.world.bids]:
            self.push(name, amount, again=False)

    def fill(self, order):
        room, taken = dict(self.room), {}
        order, waits = list(order), []
        while order:
            name = order.pop(0)
            row = self.rows[name]
            if any(stop not in taken for stop in row["after"]):
                waits.append(name)
                continue
            units = 0 if row["buy"] else min((row["units"] * min(room[key], count) // count for key, count in row["uses"].items()), default=row["units"])
            adds = nearest(Fraction(row["adds"] * units, row["units"]))
            if adds > self.world.materiality:
                for key, count in row["uses"].items():
                    room[key] -= math.ceil(Fraction(count * units, row["units"]))
                taken[name] = (units, adds)
                order, waits = waits + order, []
        return taken


def use_key(source, item, place, world):
    return ("ask", item, place) if source == "ask" else ("way", source) if any(way["id"] == source and way["most"] for way in world.ways) else None


def differences(report, twin):
    out = []

    def same(name, ours, theirs, slack=0):
        if ours != theirs and (ours is None or theirs is None or not slack or abs(ours - theirs) > slack):
            out.append(f"{name}: {theirs} in the report, {ours} here")

    found = {row["id"]: row for row in report["jobs"]["rows"]}
    for name, job in twin.world.jobs.items():
        row, hours = found.pop(name), sum(job.hours.values())
        for word in ("received", "spent", "lost"):
            same(f"{name} {word}", sum(getattr(job, word).values()), int(row[word]))
        same(f"{name} once", job.once, int(row["once"]))
        same(f"{name} spent on", dict(job.spent), {part["what"]: int(part["amount"]) for part in row["spentOn"]["rows"]})
        same(f"{name} received for", dict(job.received), {part["what"]: int(part["amount"]) for part in row["receivedFor"]["rows"]})
        same(f"{name} lost goods", dict(job.lost_goods), {part["item"]: int(part["units"]) for part in row["lostGoods"]["rows"]})
        same(f"{name} books", job.books, int(row["books"]))
        same(f"{name} kept", twin.kept(name), int(row["kept"]))
        same(f"{name} result", twin.result[name], int(row["result"]))
        same(f"{name} pilots", len(job.pilots), int(row["pilots"]))
        same(f"{name} ships", {kind: tuple(own) for kind, own in twin.crew[name].items()}, {part["kind"]: (int(part["ships"]), int(part["hoursMs"]) // HOUR) for part in row["ships"]})
        same(f"{name} per hour", nearest(Fraction(twin.result[name], hours)) if hours else None, whole(row["perHour"]))
        same(f"{name} usual", nearest(Fraction(twin.usual[name], hours)) if hours else None, whole(row["usual"]))
        same(f"{name} above", twin.above.get(name), whole(row["above"]))
        same(f"{name} goals and verdict", twin.judged(name), ([(goal["metric"], *(whole(goal[key]) for key in ("goal", "reached", "each"))) for goal in row["goals"]], row["verdict"], row["reason"]))
    same("shared", twin.result[SHARED], int(found[SHARED]["result"]) if SHARED in found else 0)
    hands = {(row["id"], own["to"], own["item"], own["place"]): (int(own["units"]), int(own["cost"]), int(own["price"]), own["source"]) for row in report["jobs"]["rows"] for own in row["gave"]["rows"]}
    same("hand-overs", twin.hands, hands)
    same("kinds", {kind: tuple(row[key] for key in ("ships", "hours", "of", "result")) for kind, row in twin.kinds.items()},
         {row["kind"]: (int(row["ships"]), int(row["hoursMs"]) // HOUR, int(row["ofMs"]), int(row["result"])) for row in report["jobs"]["usual"]["rows"]})
    world, result, trust = twin.world, report["result"], report["trust"]
    received, paid = sum(sum(job.received.values()) for job in world.jobs.values()), sum(sum(job.spent.values()) for job in world.jobs.values())
    share = math.ceil(Fraction(abs(world.gap) * WHOLE, received + paid + abs(world.gap) or 1))
    same("trust", (abs(world.gap), share, "sound" if share <= 100 else "unsure"), (int(trust["gaps"]), int(trust["share"]), trust["status"]))
    same("credits", (world.purse, received, paid, world.gap, world.purse + received - paid + world.gap, world.aside), tuple(int(result["cash"][key]) for key in ("start", "received", "paid", "unexplained", "end", "setAside")))
    same("equity", (world.owns, twin.result[SHARED] + sum(twin.result[name] for name in world.jobs)), (int(result["equity"]["start"]), int(result["netIncome"])))
    shelves = {spot: (sum(row[1] for row in rows), sum(row[2] for row in rows)) for spot, rows in world.shelf.items() if rows}
    lasts = lambda units, used: (nearest(Fraction(units * 168 * HOUR, sum(used.values()))), min(used, key=lambda job: (-used[job], job))) if any(used.values()) else (None, None)
    same("stock", {spot: (units, cost, *((None,) if (sold := twin.free.brings(*spot, units))[1] == units else (sold[0],)), *lasts(units, world.used[spot])) for spot, (units, cost) in shelves.items()},
         {(row["item"], row["place"]): (int(row["units"]), int(row["cost"]), whole(row["brings"]), whole(row["lastsMs"]), row["usedBy"]) for row in report["stock"]["rows"]})
    low = {spot: (left := shelves.get(spot, (0,))[0], start := world.began.get(spot, 0), start > left and nearest(Fraction(left * 168 * HOUR, start - left)), sum(used.values()), min(used, key=lambda job: (-used[job], job))) for spot, used in world.eaten.items()}
    same("what runs out", {spot: (left, start, ends, by) for spot, (left, start, ends, used, by) in low.items() if start > left and ends <= world.turn * HOUR and 10 * (start - left) >= used},
         {(row["item"], row["place"]): (int(row["units"]), int(row["start"]), int(row["emptyMs"]), row["usedBy"]) for row in report["stock"]["runsOut"]["rows"]})
    twin.waits(report["wheel"]["turns"][-1]["holdsBack"])
    same("routes to check", sorted(twin.routes), sorted((*ask["names"], ask["place"]) for ask in report["ask"]["rows"] if ask["says"].startswith("Check delivery")))
    for spot, (units, cost) in shelves.items():
        twin.blind[spot] += cost if twin.free.brings(*spot, units)[1] == units else 0
    same("prices to ask for", {spot: cost for spot, cost in twin.blind.items() if cost > world.materiality}, {(ask["names"][0], ask["place"]): int(ask["worth"]) for ask in report["ask"]["rows"] if ask["says"].startswith("Nobody wrote down a ")})
    idle = defaultdict(list)
    for ship in world.ships.values():
        idle[ship["kind"]] += [168 - ship["since"]] if ship["here"] and not ship["hours"] else []
    worth = lambda own, hours: nearest(Fraction(max(0, own["result"]) * sum(min(each, own["each"]) for each in hours), own["hours"]))
    same("idle ships", {kind: (len(hours), sum(hours), worth(twin.kinds[kind], hours) if kind in twin.kinds else None) for kind, hours in idle.items() if hours},
         {row["kind"]: (int(row["ships"]), int(row["hoursMs"]) // HOUR, whole(row["worth"])) for row in report["stuck"]["ships"]["rows"]})
    same("crafts", [(twin.adds, twin.saves)] if world.crafts else [], [(whole(row["adds"]), whole(row["saves"])) for row in report["crafts"]["rows"]])
    levers = {row["name"]: row for row in report["levers"]["rows"]}
    same("levers", sorted(twin.rows), sorted(row["name"] for row in report["levers"]["rows"]))
    for name, row in twin.rows.items():
        if name in levers:
            theirs, slack = levers[name], len(levers[name]["evidence"]) + 1
            crew = {}
            for own in theirs["needs"]["ships"]:
                crew.update({("ships", own["kind"], part["job"]): int(part["ships"]) for part in own["from"]})
                crew.update({("ships", own["kind"], ""): int(own["idle"])} if own["idle"] != "0" else {})
            same(f"{name} adds", row["adds"], int(theirs["adds"]), slack)
            same(f"{name} units", row["units"], int(theirs["units"]))
            same(f"{name} credits", row["credits"], int(theirs["needs"]["credits"]), slack)
            same(f"{name} ships", row["crew"], crew)
            same(f"{name} new ships", row["buy"], sum(int(own["buy"]) for own in theirs["needs"]["ships"]))
            same(f"{name} after", sorted(set(row["after"])), sorted(theirs["after"]))
            same(f"{name} per", "turn" if row["again"] else "once", theirs["per"])
            if row["again"]:
                same(f"{name} once", row.get("once", 0), whole(theirs["once"]))
    plan = {row["lever"]: int(row["units"]) for row in report["levers"]["plan"]["rows"]}
    if plan.keys() <= twin.rows.keys():
        same("levers that the plan cannot have yet", [], [name for name in plan if twin.rows[name]["buy"] or not set(twin.rows[name]["after"]) <= plan.keys()])
        used = {key: sum(Fraction(twin.rows[name]["uses"].get(key, 0) * units, twin.rows[name]["units"]) for name, units in plan.items()) for key in twin.room}
        same("what the plan uses twice", [], [key for key, count in used.items() if count > twin.room[key] + len(plan)])
    return out
