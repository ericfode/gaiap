"""Random weeks told as events, and every turn worked out a second time from what was told."""

from collections import Counter, defaultdict
import random

from wheel_cases import CR, FREE, HOUR, START, TRADE, WEEK, Case, asset, cash, good, line, raid, taken

BASE = {"fuel": 500, "plate": 600, "steel": 400}
LEAST, LIMIT, TRIP = 10 * CR, 100, 40 * HOUR
again = lambda facts: {item: min(ask, -(-sum(paid) // len(paid))) if (paid := facts.paid[item, "foundry"]) else ask for item, ask in facts.asks.items()}


class Facts:
    def __init__(self):
        self.received, self.paid = defaultdict(list), defaultdict(list)
        self.units, self.burnt, self.asks, self.bid, self.ships, self.lost, self.worked, self.there = Counter(), Counter(), {}, None, [], [], set(), set()
        self.costs = self.sold = self.outside = self.once = self.out = self.claims = self.debts = self.purse = self.gaps = self.turnover = self.fee = self.hours = 0


class Story(Case):
    def __init__(self, seed):
        self.rng = random.Random(seed)
        super().__init__(2, stock=[("crystal", 900, 0)])
        self.fleet, self.shelf, self.weeks, self.bids, self.calm, self.number, self.due = {1, 2}, Counter(), [], self.rng.random() < 0.5, self.rng.random() < 0.4, 2, str(START + 99 * WEEK)
        self.mapped, self.flown, self.fuel = self.rng.random() < 0.5, 0, 0
        for _ in range(self.rng.randint(2, 6)):
            self.live()

    def near(self, price):
        return price if self.calm else self.rng.randint(price * 8 // 10, price * 12 // 10)

    def moved(self, amount):
        self.facts.purse += amount
        self.facts.turnover += abs(amount)

    def got(self, name, hour, word, amount, **line_fields):
        self.cash += amount
        self.moved(amount)
        self.tell(f"{name}-{self.week}", self.at(hour), "collect", {"from": [line(word, amount, **line_fields)], "to": [cash()]}, party="vega", purpose=TRADE)
        return amount

    def cost(self, name, hour, word, amount):
        if self.cash >= amount:
            self.moved(-amount)
            self.tell(f"{name}-{self.week}", self.at(hour), "spend", {"by": self.pays(amount), "into": [line(word)]}, party="yard", **FREE)
            return amount
        return 0

    def live(self):
        rng, facts = self.rng, Facts()
        self.facts, facts.there = facts, set(self.fleet)
        if rng.random() < 0.1 and self.cash >= 900 * CR:
            self.add(self.near(700) * CR, 1)
        rich = self.cash >= 2000 * CR and not self.calm
        plates, repair = 100 if self.calm else rng.choice((50, 80, 100)), rng.choice((0, 0, 5, 20)) * rich
        ships = sorted(rng.sample(sorted(self.fleet), len(self.fleet) if self.calm else rng.randint(0, len(self.fleet))))[:max(0, self.cash - 2000 * CR) // (1100 * CR)]
        needs = {"fuel": 40 * len(ships), "plate": plates * len(ships), "steel": repair}
        for item in BASE:
            need, each = max(0, needs[item] - self.shelf[item]), self.near(BASE[item])
            for name, units, price in (("buy", need, each), ("spare", rng.choice((0, 0, 20, 60)) * rich, each + 50)):
                if units:
                    self.moved(-units * price)
                    self.buy(item, units, price, name=name)
                    facts.paid[item, "foundry"] += [price] * units
            facts.units[item] = len(facts.paid[item, "foundry"]) - needs[item]
            self.shelf[item] += facts.units[item]
        if repair:
            self.tell(f"repair-{self.week}", self.at(4), "use", {"goods": [good("steel", repair)], "into": [line("upkeep")]}, **FREE)
        for word in [word for word in ("upkeep", "fee", "fee:toll", "tax") if rng.random() < 0.1]:
            facts.costs += self.cost(word.replace(":", "-"), 5, word, rng.choice((9, 90, 900)) * CR)
        self.money()
        self.lamps()
        each, sold = self.near(1500), rng.randint(0, self.shelf["aurora"] // 10) * 10
        for ship in ships:
            self.carry(ship, "plate", plates)
            sold += plates - rng.choice((0, 0, 10, 30)) * rich
            facts.worked.add(ship)
        first = min(sold, rng.choice((60, 120, 999)))
        for name, units, price in (("plates", first, each), ("rest", sold - first, each * 7 // 10)):
            if units:
                self.sell("plate", units, price, f"{name}-{self.week}")
                self.moved(units * price)
                facts.received["plate", "aurora"] += [price] * units
        facts.hours, facts.units["aurora"] = 40 * len(ships), plates * len(ships) - sold
        self.shelf["aurora"] += facts.units["aurora"]
        self.flown, self.fuel = self.flown + plates * len(ships), self.fuel + facts.hours
        facts.trip = (100, 40) if self.mapped else (self.flown or 1, self.fuel)
        if rng.random() < 0.3 and self.fleet:
            ship = rng.choice(sorted(self.fleet))
            self.fleet, facts.there = self.fleet - {ship}, facts.there - {ship}
            facts.lost.append(ship)
            raid(self, ship, 120)
        if rng.random() < 0.15 and self.fleet:
            ship, facts.sold = rng.choice(sorted(self.fleet)), self.near(500) * CR
            self.fleet, facts.there = self.fleet - {ship}, facts.there - {ship}
            self.cash += facts.sold
            self.moved(facts.sold)
            self.tell(f"sold-{ship}", self.at(158), "sell", {"plant": [asset(f"ship:hauler-{ship}", facts.sold)], "by": [cash()]}, party="kestrel", **FREE)
        for name in [name for name, units in self.shelf.items() if units > 0 and rng.random() < 0.2]:
            facts.burnt[name] = rng.randint(1, self.shelf[name])
            self.shelf[name] -= facts.burnt[name]
            self.tell(f"fire-{name}-{self.week}", self.at(121), "lose", {"goods": [good("plate" if name == "aurora" else name, facts.burnt[name])], "cause": "fire"}, place="aurora" if name == "aurora" else "foundry", purpose=TRADE)
        while rng.random() < 0.3 and self.cash >= 900 * CR:
            self.add(self.near(700) * CR, 160)
        self.end_week()

    def add(self, price, hour):
        self.number += 1
        self.ship(self.number, hour=hour, each=price)
        self.moved(-price)
        self.fleet.add(self.number)
        self.facts.ships.append((self.number, price))

    def money(self):
        rng, facts = self.rng, self.facts
        amount = rng.randint(1, 1500) * CR
        match rng.randint(0, 20):
            case 0:
                facts.outside += self.got("loan", 6, "borrowed", amount, lot=f"loan-{self.week}", dueMs=self.due)
            case 1:
                facts.outside += self.got("founder", 6, "contributed", amount)
            case 2:
                facts.once += self.got("prize", 6, "grant", amount)
            case 3:
                facts.out += self.cost("shared", 7, "distributed", amount)
            case 4:
                facts.costs += self.cost("fine", 7, "penalty", amount)
            case 5 if self.cash >= amount:
                self.moved(-amount)
                self.tell(f"robbed-{self.week}", self.at(7), "lose", {"cash": taken(self, amount // CR), "cause": "theft"}, purpose=TRADE)
                facts.once -= amount
            case 6:
                self.tell(f"rent-{self.week}", self.at(7), "spend", {"by": [line("payable", amount, lot=f"rent-{self.week}", dueMs=self.due)], "into": [line("upkeep")]}, party="yard", **FREE)
                facts.costs, facts.debts = facts.costs + amount, facts.debts - amount
            case 7:
                self.tell(f"berth-{self.week}", self.at(7), "earn", {"services": [line("berth", amount)], "by": [line("receivable", lot=f"berth-{self.week}", dueMs=self.due)]}, party="guests", **FREE)
                facts.received["berth", ""] = [amount]
                facts.claims += amount

    def lamps(self):
        rng, facts = self.rng, self.facts
        count, fee, each = rng.randint(1, 90), rng.randint(1, 200) * CR, rng.randint(50, 900)
        if rng.random() < 0.3 and not self.calm and self.cash >= fee:
            self.make("lamp", count, fee, ("crystal", count))
            self.moved(-fee)
            facts.fee, facts.costs = fee, facts.costs + fee
            self.sell("lamp", count, each, f"lamps-{self.week}", place="foundry")
            self.moved(count * each)
            facts.received["lamp", "foundry"] = [each] * count

    def end_week(self):
        rng, facts = self.rng, self.facts
        gap = rng.choice((*[0] * 18, 1, -1)) * rng.randint(1, 60) * CR
        self.cash += gap
        self.moved(gap)
        facts.once, facts.gaps = facts.once + gap, abs(gap)
        facts.asks = {item: self.near(price) for item, price in BASE.items()} | {"hauler": self.near(700) * CR}
        facts.bid = self.near(1500) if self.bids else None
        self.close(bids=[("plate", "aurora", facts.bid, 100)] if self.bids else (), **facts.asks)
        self.weeks.append(facts)

    def policy(self):
        return super().policy(**{} if self.mapped else {"ways": []})

    def told(self):
        return worked_out(self.weeks, self.mapped or any(facts.worked for facts in self.weeks))


def worth(facts, asks, item, units):
    carried, fuel = facts.trip
    away = -(-abs(units["aurora"]) * (carried * asks["plate"] + fuel * asks["fuel"]) // carried) if item == "plate" else 0
    return units[item] * asks[item] + (away if units["aurora"] > 0 else -away)


def left(now, asks, old, lamps):
    stock = sum(worth(now, asks, item, now.units) for item in BASE) - lamps
    lost = len(now.lost) * asks["hauler"] + sum(worth(now, asks, item, now.burnt) for item in BASE)
    return stock, lost, sum(map(sum, old.received.values())) - sum(map(sum, old.paid.values())) - now.costs + stock - lost


def repriced(now, before):
    old, missing = Facts(), 0
    for name, worse in (("received", min), ("paid", max)):
        for key, today in getattr(now, name).items():
            quotes = [before.asks[key[0]]] * 9000 if name == "paid" else [before.bid] * 100 if key[0] == "plate" and before.bid else []
            known = getattr(before, name).get(key) or quotes if key[1] else today
            missing += 0 if known else sum(today)
            getattr(old, name)[key] = known[:len(today)] + [worse(known[-1], price) for price in today[len(known):]] if known else today
    return old, missing


def verdict(known, left, before, growth, works, paid):
    return next(name for name, fits in (("unknown", not known), ("runs down", left <= 0), ("slows", left < before - LEAST), ("stands", left <= before + LEAST),
                                        ("lifted", growth <= LEAST or not works), ("pushed", not paid), ("turns", True)) if fits)


def worked_out(weeks, watched):
    owed, savings, away, missed, due, prices, on_top, turns = Counter(), 0, 0, 0, 0, {}, {}, []
    for at, now in enumerate(weeks):
        brought = lambda facts: max(0, sum(facts.received["lamp", "foundry"]) - now.fee) if now.received["lamp", "foundry"] else 0
        asks = again(now)
        stock, lost, over = left(now, asks, now, brought(now))
        rows, back, traded = [], 0, now.sold
        for item in ("hauler", *BASE):
            net = -len(now.lost) * asks[item] if item == "hauler" else worth(now, asks, item, now.units) - worth(now, asks, item, now.burnt)
            added, gone = now.ships if item == "hauler" else [(None, max(0, net))], max(0, -net)
            back, owed[item] = back + owed[item], owed[item] + gone
            for ship, price in added:
                new, owed[item] = max(0, price - owed[item]), max(0, owed[item] - price)
                rows.append((ship, price, max(0, new - traded) if ship else new))
                traded -= new - rows[-1][2]
            back -= owed[item]
        prices |= {ship: price for ship, price in now.ships}
        on_top |= {ship: TRIP * new // price for ship, price, new in rows if ship}
        put = sum(new for _, _, new in rows)
        own = min(put, max(0, over))
        saved = min(put - own, max(0, savings))
        early = sum(new for ship, _, new in rows if ship in now.worked)
        fits = savings >= 0 and savings + max(0, over) >= early
        rest = savings + over - put
        savings = max(0, rest - now.out) if rest > 0 else rest
        lazy = {ship for ship in prices if watched and ship in now.there - now.worked}
        sound = now.gaps * 10_000 <= now.turnover * LIMIT
        turn = {"received": sum(map(sum, now.received.values())), "paid": sum(map(sum, now.paid.values())) + now.costs, "stock": stock, "lost": lost, "left": over,
                "once": now.once + traded + brought(now), "outside": now.outside, "put": put, "own": own, "saved": saved, "pushed": put - own - saved, "unpaid": max(0, -savings), "ready": put, "out": now.out,
                "credits": now.purse, "claims": now.claims, "debts": now.debts, "back": back, "gaps": now.gaps, "idle": sum(prices[ship] for ship in lazy), "work": now.hours * HOUR,
                "verdict": "unknown", "rows": rows, "sound": sound, **dict.fromkeys(("more", "hours", "use", "prices", "spared", "growth", "payback"))}
        if at:
            before, last = weeks[at - 1], turns[-1]
            old, missing = repriced(now, before)
            _, dear, same = left(now, again(before), old, brought(old))
            pace, step = max(0, last["left"] + last["lost"]), now.hours - before.hours
            hours = 0 if not before.hours else abs(pace * step) // before.hours * (1 if pace * step > 0 else -1)
            total, change = over - last["left"], over - same
            rest = total - change + dear - last["lost"]
            flown = TRIP * (len(now.worked) - len(before.worked)) - sum(on_top.get(ship, 0) for ship in now.worked - before.worked)
            home, gone = min(max(0, flown), away), min(max(0, -flown), TRIP * len({*before.lost, *now.lost} & (before.worked - now.worked)))
            part = missed * home // away if home else 0
            back = min(max(0, rest), due + part)
            took = max(0, last["left"] + last["lost"] + last["paid"])
            fell = min(max(0, -rest) * gone // -flown, took * gone // (TRIP * len(before.worked))) if gone else 0
            away, missed, due = away - home + gone, missed - part + fell, min(part, due + part - back)
            spared = max(0, last["lost"] - dear) + back
            growth = total - change - spared
            needed = missing > 0 and over > 0 and total > LEAST and abs(growth - LEAST) <= missing
            asleep, awake = (sum(new for ship, _, new in last["rows"] if ship in ships) for ships in (lazy, now.worked))
            turn |= {"more": total, "hours": hours, "prices": change, "use": total - change - hours, "spared": spared, "growth": growth,
                     "payback": -(-last["put"] * 10_000 // growth) if growth > 0 and 0 < last["put"] <= 2 * awake else None,
                     "verdict": verdict(sound and last["sound"] and not needed, over, last["left"], growth, asleep * 2 <= last["put"], fits)}
        turns.append(turn)
    return turns
