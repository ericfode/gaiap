"""Make random journals of the Lantern world: sensible entries mixed with short, late, corrected, undated and circular ones."""

import random
import re

from flow_journals import Journal, policy, purpose
from flow_twin import CHART, MARKS, Entry

LEVELS = ("standing", "initiative", "project", "order", "order")
PLACES, ITEMS = ("aurora", "borealis", "quarry", "foundry"), ("fuel", "ore", "plates", "water")
PURPOSES = ("mining", "hauling", "selling", "upkeep", "trading", "side-job", "-")
LOTS = {"job": ("job-1", "job-2", "job-3"), "run": ("run-1", "run-2"), "trip": ("trip-1", "trip-2"), "bill": ("bill-1", "bill-2"), "ship": ("ship-1", "ship-2"),
    "loan": ("loan-1", "loan-2", "bill-1"), "set": ("set-1", "set-2"), "own": ("own-1", "own-2")}
PILOTS, PARTIES, METRICS = ("pilot-1", "pilot-2", "pilot-3", "-"), ("vega", "kestrel", "guest"), ("bars", "visits")
MONEY = ("asset:cash", "asset:restricted", "asset:receivable", "asset:advance", "asset:stock", "asset:writedown", "asset:wip:goods", "asset:wip:labor", "asset:plant", "asset:wear",
    "asset:plant:building:goods", "asset:right", "liability:payable", "liability:borrowed", "liability:unearned", "equity:contributed", "equity:distributed",
    "revenue:goods", "revenue:service", "revenue:recovery", "revenue:grant", "expense:goods", "expense:fuel", "expense:loss:storm", "expense:shrinkage", "expense:waste",
    "expense:tax", "expense:interest", "expense:aid", "expense:wear", "expense:idle", "expense:labor")
GOODS = ("held:free", "held:reserved", "held:transit", "held:job", "held:away", "held:service", "in:bought", "in:mined", "in:made", "in:given", "in:found", "out:sold", "out:used",
    "out:spent", "out:lost", "out:missing", "out:given")
THINGS = ("hauler", "tank")
OWED = (("asset:receivable", "asset:advance", "asset:lent", "asset:lent"), ("liability:payable", "liability:borrowed", "liability:unearned"))
EFFORT = ("time:available", "time:work", "time:travel", "time:wait", "time:idle", "time:offline")


def turned(line):
    unit, amount, move = line.split(" ", 2)
    return f"{unit} {amount} {' > '.join(reversed(move.split(' > ')))}"


class World:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.stock = {(place, item): [0, 0] for place in PLACES for item in ITEMS}
        self.jobs = {lot: 0 for lot in LOTS["job"] + LOTS["run"]}
        self.receipts, self.blank = {}, self.r.random() < 0.3
        self.claims, self.lacking = {}, {}
        self.bought, self.free, self.things, self.tours, self.aside, self.shared, self.deals, self.berths = [], [], {}, {}, [], [], [], {}
        self.odd = self.r.choice((0, 0.05, 0.4))

    def pick(self, options):
        return self.r.choice(tuple(options))

    def at(self, place=None, lot=None, party=None):
        words = [f"purpose={self.pick(PURPOSES)}", f"actor={self.pick(PILOTS)}", f"place={place or self.pick(PLACES)}"]
        return " ".join(words + [f"lot={lot}"] * bool(lot) + [f"party={party}"] * bool(party))

    def shelf(self):
        filled = [key for key, (units, _) in self.stock.items() if units]
        return self.pick(filled) if filled and self.r.random() < 0.95 else (self.pick(PLACES), self.pick(ITEMS))

    def take(self, place, item):
        units, cost = self.stock[place, item]
        out = self.r.randint(1, max(units, 1)) if units and self.r.random() < 0.7 else max(units, self.r.randint(1, 9))
        part = (2 * cost * out + units) // (2 * units) if units and out <= units else cost + self.r.randint(0, 5)
        self.stock[place, item] = [max(units - out, 0), max(cost - part, 0)]
        return out, part

    def put(self, place, item, units, cost):
        self.stock[place, item][0] += units
        self.stock[place, item][1] += cost

    def paid(self, amount, line):
        return line if amount else ""

    def buy(self):
        place, item, units, cost = self.pick(PLACES), self.pick(ITEMS), self.r.randint(1, 60), self.r.randint(1, 900)
        self.put(place, item, units, cost)
        purse = self.pick(("asset:cash place=treasury", "asset:cash place=treasury", "liability:payable lot=bill-1", "asset:advance lot=bill-2"))
        extra = f"\ncr {self.r.randint(1, 40)} asset:cash place=treasury > {self.pick(('expense:fee', f'asset:stock item={item}'))}" if self.r.random() < 0.3 else ""
        party = self.pick(PARTIES)
        at = self.at(place, party=party)
        self.bought.append((place, item, at))
        self.deals.append([place, item, units, cost, party])
        return "buy", at, f"cr {cost} {purse} > asset:stock item={item}\nitem:{item} {units} in:bought > held:free{extra}"

    def gain(self):
        place, item, units, how = self.pick(PLACES), self.pick(ITEMS), self.r.randint(1, 40), self.pick(("in:mined", "in:given", "in:bought", "in:bought", "in:salvaged"))
        self.put(place, item, units, 0)
        if how == "in:bought":
            self.free.append((place, item))
        paper = f"\nunpriced:{item} {self.r.randint(1, units)} {how} > held:free" if self.blank else ""
        return "gain", self.at(place), f"item:{item} {units} {how} > held:free{paper}"

    def bill(self):
        place, item = self.pick(self.free) if self.free and self.r.random() < 0.8 else self.shelf()
        cost = self.r.randint(1, 300)
        self.put(place, item, 0, cost)
        paper = f"\nunpriced:{item} {self.r.randint(1, 9)} held:free > in:bought" if self.blank else ""
        return "bill", self.at(place, party="vega"), f"cr {cost} asset:cash place=treasury > asset:stock item={item}{paper}"

    def carry(self):
        place, item = self.shelf()
        units, cost = self.take(place, item)
        there = self.pick(PLACES)
        if there == place:
            return self.work()
        self.put(there, item, units, cost)
        money = self.paid(cost, f"cr {cost} asset:stock item={item} place={place} > asset:stock item={item} place={there} allocated\n")
        return "move", self.at(), f"{money}item:{item} {units} held:free place={place} > held:free place={there}"

    def depart(self):
        place, item = self.shelf()
        units, _ = self.take(place, item)
        return "depart", self.at(place, self.pick(LOTS["trip"])), f"item:{item} {units} held:free lot=- > held:transit place=-"

    def arrive(self):
        place, item, units = self.pick(PLACES), self.pick(ITEMS), self.r.randint(1, 20)
        self.put(place, item, units, 0)
        return "arrive", self.at(place, self.pick(LOTS["trip"])), f"item:{item} {units} held:transit place=- > held:free lot=-"

    def reserve(self):
        place, item = self.shelf()
        own, (units, cost) = self.r.random() < 0.35, self.take(place, item)
        lot, word = self.pick(LOTS["own" if own else "set"]), self.pick(("reserve", "ask", "contract", "job"))
        if not own:
            self.put(place, item, units, cost)
        self.aside.append([lot, place, item, units, cost if own else None])
        money = self.paid(cost if own else 0, f"cr {cost} asset:stock item={item} lot=- > asset:stock item={item} allocated\n")
        mark = f"\ncount 1 memo:contra > memo:open:{word}" if self.r.random() < 0.7 else ""
        return "begin", self.at(place, lot), f"{money}item:{item} {units} held:free lot=- > held:reserved{mark}"

    def earmark(self):
        place, item, units, how = self.pick(PLACES), self.pick(ITEMS), self.r.randint(1, 40), self.pick(("in:bought", "in:bought", "in:given", "in:made"))
        own, cost = self.r.random() < 0.35, self.r.randint(1, 500) if how == "in:bought" and self.r.random() < 0.6 else 0
        lot = self.pick(LOTS["own" if own else "set"])
        if not own:
            self.put(place, item, units, cost)
        self.aside.append([lot, place, item, units, cost if own else None])
        money = self.paid(cost, f"cr {cost} asset:cash place=treasury lot=- > asset:stock item={item}{'' if own else ' lot=-'}\n")
        home = self.pick(("held:free lot=-", "held:free lot=-", "held:reserved"))
        paper = f"\nunpriced:{item} {self.r.randint(1, units)} {how} > {home}" if self.blank and not cost else ""
        return "buy", self.at(place, lot, party=self.pick(PARTIES)), f"{money}item:{item} {units} {how} > held:reserved{paper}"

    def hand(self):
        if not self.aside:
            return self.reserve()
        row = self.aside.pop(self.r.randrange(len(self.aside)))
        lot, place, item, held, own = row
        units = held if self.r.random() < 0.6 else self.r.randint(1, held)
        pool = self.stock[place, item] if own is None else [held, own]
        cost = (2 * pool[1] * units + pool[0]) // (2 * pool[0]) if units <= pool[0] else pool[1]
        if own is None:
            self.stock[place, item] = [max(pool[0] - units, 0), pool[1] - cost]
        if units < held:
            self.aside.append([lot, place, item, held - units, None if own is None else own - cost])
        stock, there, act = f"asset:stock item={item}{' lot=-' if own is None else ''}", self.pick(PLACES), self.r.random()
        if act < 0.3:
            self.put(place, item, units, cost)
            money = self.paid(0 if own is None else cost, f"cr {cost} {stock} > asset:stock item={item} lot=- allocated\n")
            return "close", self.at(place, lot), f"{money}item:{item} {units} held:reserved > held:free lot=-"
        if act < 0.45 and there != place:
            self.put(there, item, units, cost)
            money = self.paid(cost, f"cr {cost} {stock} > asset:stock item={item} place={there} lot=- allocated\n")
            return "move", self.at(place, lot), f"{money}item:{item} {units} held:reserved > held:free place={there} lot=-"
        job = self.pick(LOTS["job"])
        way, word = self.pick((("out:sold", "expense:goods"), ("out:sold", "expense:goods"), ("out:lost", "expense:loss:raid"), ("out:used", "expense:supplies"), (f"out:spent lot={job}", f"asset:wip:goods lot={job}")))
        self.jobs[job] += cost if word.startswith("asset") else 0
        money = self.paid(cost, f"cr {cost} {stock} > {word if ' ' in word else f'{word} item={item}'} allocated\n")
        price = f"cr {self.r.randint(1, 900)} revenue:goods item={item} > asset:cash place=treasury lot=-\n" if way == "out:sold" else ""
        return "sell", self.at(place, lot, party=self.pick(PARTIES)), f"{price}{money}item:{item} {units} held:reserved > {way}"

    def feed(self):
        place, item = self.shelf()
        units, cost = self.take(place, item)
        lot = self.pick(LOTS["job"])
        self.jobs[lot] += cost
        money = self.paid(cost, f"cr {cost} asset:stock item={item} lot=- > asset:wip:goods allocated\n")
        return "use", self.at(place, lot), f"{money}item:{item} {units} held:free lot=- > out:spent"

    def burn(self):
        place, item = self.shelf()
        units, cost = self.take(place, item)
        lot = self.pick(LOTS["run"])
        if self.r.random() < 0.5:
            self.jobs[lot] += cost
            money = self.paid(cost, f"cr {cost} asset:stock item={item} lot=- > asset:wip:fuel allocated\n")
        else:
            money = self.paid(cost if self.r.random() < 0.8 else 0, f"cr {cost} asset:stock item={item} lot=- > expense:fuel item={item} allocated\n")
        return "use", self.at(place, lot), f"{money}item:{item} {units} held:free lot=- > out:used"

    def pay(self):
        lot, cost = self.pick(LOTS["job"] + LOTS["run"]), self.r.randint(1, 200)
        self.jobs[lot] += cost
        return "spend", self.at(lot=lot), f"cr {cost} asset:cash place=treasury > asset:wip:labor"

    def make(self):
        lot = self.pick(LOTS["job"] + LOTS["run"])
        place, item, units, whole = self.pick(PLACES), self.pick(ITEMS), self.r.randint(1, 30), self.jobs[lot]
        cost = whole if self.r.random() < 0.6 else self.r.randint(0, whole)
        self.jobs[lot] -= cost
        self.put(place, item, units, cost)
        first = self.r.randint(0, cost)
        money = "".join(f"cr {part} asset:wip:{word} > asset:stock item={item} lot=- allocated\n" for part, word in ((first, "goods"), (cost - first, "labor")) if part)
        more = ""
        if self.r.random() < 0.4:
            other, count, worth = self.pick(ITEMS), self.r.randint(1, 9), self.r.randint(1, 30)
            more = f"\ncr {worth} asset:wip:goods > asset:stock item={other} lot=- allocated\nitem:{other} {count} in:made > held:free lot=-"
            self.put(place, other, count, worth)
        return "yield", self.at(place, lot), f"{money}item:{item} {units} {self.pick(('in:made', 'in:mined'))} > held:free lot=-{more}"

    def scrap(self):
        lot = self.pick(LOTS["job"] + LOTS["run"])
        cost, self.jobs[lot] = max(self.jobs[lot], 1), 0
        return "close", self.at(lot=lot), f"cr {cost} asset:wip:{self.pick(('goods', 'labor', 'fuel'))} > {self.pick(('expense:loss:storm', 'expense:fuel', 'asset:wip:goods lot=job-1'))}"

    def sell(self):
        place, item = self.shelf()
        units, cost = self.take(place, item)
        money = self.paid(cost, f"cr {cost} asset:stock item={item} > expense:goods item={item} allocated\n")
        purse = self.pick(("asset:cash place=treasury", "asset:cash place=treasury", "asset:receivable lot=bill-1"))
        return "sell", self.at(place, party=self.pick(PARTIES)), f"cr {self.r.randint(1, 900)} revenue:goods item={item} > {purse}\n{money}item:{item} {units} held:free > out:sold"

    def resell(self):
        deals = [deal for deal in self.deals if self.stock[deal[0], deal[1]][0]]
        if not deals:
            return self.sell()
        deal = self.pick(deals)
        place, item, units, cost, party = deal
        held, worth = self.stock[place, item]
        most = min(units, held)
        part = most if self.r.random() < 0.6 else self.r.randint(1, most)
        came = worth if part == held else min(worth, (2 * cost * part + units) // (2 * units))
        self.stock[place, item] = [held - part, worth - came]
        deal[2:4] = [units - part, cost - min(cost, came)]
        self.deals = [other for other in self.deals if other[2]]
        if self.r.random() < 0.25:
            return self.swapback(place, item, part, came, party)
        price, purse = self.r.randint(0, 2 * came + 9), self.pick(("asset:cash place=treasury", "asset:cash place=treasury", "asset:receivable lot=bill-1"))
        lines = [self.paid(min(price, came), f"cr {min(price, came)} asset:stock item={item} > {purse}"), self.paid(price > came, f"cr {price - came} revenue:gain item={item} > {purse}"),
            self.paid(came > price, f"cr {came - price} asset:stock item={item} > expense:other item={item}"), f"item:{item} {part} held:free > in:bought"]
        if held > part and self.r.random() < 0.3:
            more, dear = self.take(place, item)
            lines += [f"cr {self.r.randint(1, 900)} revenue:goods item={item} > {purse}", self.paid(dear, f"cr {dear} asset:stock item={item} > expense:goods item={item} allocated"), f"item:{item} {more} held:free > out:sold"]
        return "sell", self.at(place, party=party), "\n".join(line for line in lines if line)

    def swapback(self, place, item, part, came, party):
        other, count, cash = self.pick([name for name in ITEMS if name != item]), self.r.randint(1, 30), self.r.choice((0, 0, self.r.randint(0, came)))
        way = self.pick(("swap", "swap", "swap", "expense:aid", "equity:distributed"))
        if way != "swap":
            return "use", self.at(place, party=party), self.paid(came, f"cr {came} asset:stock item={item} > {way}\n") + f"item:{item} {part} held:free > in:bought"
        held, worth = self.stock[place, item]
        more, dear = self.take(place, item) if held and self.r.random() < 0.4 else (0, 0)
        self.put(place, other, count, came + dear - cash)
        lines = [self.paid(came + dear - cash, f"cr {came + dear - cash} asset:stock item={item} > asset:stock item={other} allocated"), self.paid(cash, f"cr {cash} asset:stock item={item} > asset:cash place=treasury allocated"),
            f"item:{item} {part} held:free > in:bought", f"item:{item} {more} held:free > out:sold" if more else "", f"item:{other} {count} in:bought > held:free"]
        return "buy", self.at(place, party=party), "\n".join(line for line in lines if line)

    def lose(self):
        place, item = self.shelf()
        units, cost = self.take(place, item)
        way, word = self.pick((("out:lost", "expense:loss:raid"), ("out:missing", "expense:shrinkage"), ("out:used", "expense:supplies"), ("out:given", "expense:aid")))
        money = self.paid(cost, f"cr {cost} asset:stock item={item} > {word} item={item} allocated\n")
        return "lose", self.at(place), f"{money}item:{item} {units} held:free > {way}"

    def nameless(self, place, lot=None, party=None):
        purpose, *words = self.at(place, lot, party).split()
        return " ".join(["purpose=-" if self.r.random() < 0.6 else purpose, *words])

    def spoil(self):
        place, item = self.shelf()
        units, cost = self.take(place, item)
        way, word = self.pick((("out:lost", "expense:loss:raid"), ("out:lost", "expense:loss:raid"), ("out:lost", "expense:waste"), ("out:missing", "expense:shrinkage"), ("out:used", "expense:fuel")))
        money = self.paid(cost, f"cr {cost} asset:stock item={item} > {word} item={item} allocated\n")
        return "lose", self.nameless(place), f"{money}item:{item} {units} held:free > {way}"

    def mark(self):
        place, item = self.shelf()
        cost = self.stock[place, item][1]
        if not cost:
            return self.buy()
        less = self.r.randint(1, cost)
        self.stock[place, item][1] -= less
        return "mark", self.nameless(place), f"cr {less} asset:writedown item={item} > expense:impairment:price item={item} estimated"

    def regain(self):
        place, item, units, worth = self.pick(PLACES), self.pick(ITEMS), self.r.randint(1, 20), self.r.randint(1, 200)
        if self.r.random() < 0.4:
            return "recover", self.nameless(place, party="vega"), f"cr {worth} revenue:recovery item={item} > asset:cash place=treasury"
        self.put(place, item, units, worth)
        return "recover", self.nameless(place), f"cr {worth} revenue:recovery item={item} > asset:stock item={item}\nitem:{item} {units} in:salvaged > held:free"

    def trust(self):
        lot, party, price = f"claim-{self.r.randint(1, 5)}", self.pick(PARTIES), self.r.randint(1, 400)
        self.claims[lot, party] = self.claims.get((lot, party), 0) + price
        return "sell", self.at(self.pick(PLACES), lot, party), f"cr {price} revenue:service lot=- > asset:receivable"

    def forgive(self):
        owed = [key for key, left in self.claims.items() if left]
        if not owed:
            return self.trust()
        lot, party = self.pick(owed)
        part = self.r.randint(1, self.claims[lot, party])
        way = self.pick(("asset:receivable > expense:credit", "asset:receivable > expense:credit", "asset:allowance > expense:credit", "asset:receivable > asset:cash place=treasury lot=-"))
        self.claims[lot, party] -= 0 if "allowance" in way else part
        return "forgive", self.nameless(self.pick(PLACES), lot, party), f"cr {part} {way}"

    def owe(self):
        way = self.pick(("asset:cash place=treasury lot=- > asset:lent", "asset:cash place=treasury lot=- > asset:advance", "liability:payable lot=debt-1 > asset:lent", "liability:payable lot=debt-1 > asset:advance",
            "asset:cash place=treasury lot=- > liability:payable lot=debt-1", "equity:contributed lot=- > asset:receivable", "asset:lent > asset:cash place=treasury lot=-", "asset:advance > asset:cash place=treasury lot=-"))
        return "lend", self.nameless(self.pick(PLACES), f"tie-{self.r.randint(1, 4)}", self.pick(PARTIES)), f"cr {self.r.randint(1, 400)} {way}"

    def lacks(self, name):
        known = [key for key, (left, *_) in self.lacking.items() if left]
        if known and self.r.random() < 0.4:
            key = self.pick(known)
            left, place, item = self.lacking[key]
            part = self.r.randint(1, left)
            self.lacking[key][0] -= part
            way = self.pick(("expense:loss:theft", "expense:goods", "expense:shrinkage"))
            return "clear", self.nameless(place), f"cr {part} equity:unidentified item={item} > {way} item={item} clears={key}:0"
        place, item = self.shelf()
        units, cost = self.take(place, item)
        if not cost:
            return self.buy()
        self.lacking[name] = [cost, place, item]
        return "count", self.nameless(place), f"cr {cost} asset:stock item={item} > equity:unidentified item={item} unexplained\nitem:{item} {units} held:free > out:missing unexplained"

    def found(self):
        place, item, units = self.pick(PLACES), self.pick(ITEMS), self.r.randint(1, 9)
        self.put(place, item, units, 0)
        return ("count", self.at(place), f"item:{item} {units} in:found > held:free") if self.r.random() < 0.7 else \
            ("explain", self.at(place), f"item:{item} {units} in:mined > in:found")

    def refund(self):
        place, item, at = self.pick(self.bought) if self.bought and self.r.random() < 0.8 else (*self.shelf(), self.at(party="vega"))
        units, cost = self.take(place, item)
        money = self.paid(cost, f"cr {cost} asset:stock item={item} place={place} > asset:cash place=treasury\n")
        return "refund", at, f"{money}item:{item} {units} held:free place={place} > in:bought"

    def barter(self):
        place, item = self.shelf()
        units, cost = self.take(place, item)
        other, count = self.pick(ITEMS), self.r.randint(1, 30)
        if other == item:
            return self.work()
        self.put(place, other, count, cost)
        way, where = self.pick((("out:sold", "in:bought"), ("out:sold", "in:bought"), ("out:spent", "in:made")))
        money = self.paid(cost, f"cr {cost} asset:stock item={item} > asset:stock item={other} allocated\n")
        return "buy", self.at(place, party=self.pick(PARTIES)), f"{money}item:{item} {units} held:free > {way}\nitem:{other} {count} {where} > held:free"

    def launch(self):
        thing, place, cost = self.pick(THINGS), self.pick(PLACES), self.r.randint(1, 900)
        lot, job = f"{thing}-{self.r.randint(1, 99)}", self.pick(LOTS["job"])
        self.things[lot] = [thing, place, cost]
        how = self.pick(("in:bought", "in:bought", "in:made", "in:made", "in:given", "in:looted"))
        near = f"item={thing} lot={lot}"
        if how == "in:made" and self.jobs[job]:
            self.things[lot][2] = cost = self.r.randint(1, self.jobs[job])
            self.jobs[job] -= cost
            first = self.r.randint(0, cost)
            money = "\n".join(f"cr {part} asset:wip:{word} > asset:plant {near}" for part, word in ((first, "goods"), (cost - first, "labor")) if part)
        elif how == "in:bought":
            money = f"cr {cost} asset:cash place=treasury lot=- > asset:plant {near}"
        else:
            self.things[lot][2], money = 0, ""
        if money and self.r.random() < 0.3:
            fitted, units = self.shelf(), None
            if self.stock[fitted][1]:
                units, more = self.take(*fitted)
                self.things[lot][2] += more
                money += self.paid(more, f"\ncr {more} asset:stock item={fitted[1]} place={fitted[0]} lot=- > asset:plant {near}") + f"\nitem:{fitted[1]} {units} held:free place={fitted[0]} lot=- > out:spent"
        return "buy", self.at(place, job, party=self.pick(PARTIES)), f"{money}\nitem:{thing} 1 {how} lot={lot} > held:service lot={lot}"

    def berth(self):
        if not self.berths or self.r.random() < 0.4:
            lot, cost = f"berth-{self.r.randint(1, 99)}", self.r.randint(1, 400)
            self.berths[lot] = self.berths.get(lot, 0) + cost
            return "begin", self.at(party=self.pick(PARTIES)), f"cr {cost} asset:cash place=treasury > asset:right lot={lot}"
        lot = self.pick(sorted(self.berths))
        cost, purse, price = self.berths.pop(lot), self.pick(("asset:cash place=treasury", "asset:receivable lot=bill-1")), self.r.randint(1, 600)
        parts = (min(cost, price), f"asset:right lot={lot} > {purse}"), (price - cost, f"revenue:gain lot={lot} > {purse}"), (cost - price, f"asset:right lot={lot} > expense:other lot={lot}")
        return "sell", self.at(party=self.pick(PARTIES)), "\n".join(f"cr {amount} {line}" for amount, line in parts if amount > 0)

    def retire(self):
        if not self.things:
            return self.launch()
        lot = self.pick(sorted(self.things))
        thing, place, cost = self.things.pop(lot)
        near, act = f"item={thing} lot={lot}", self.r.random()
        if act < 0.35 and cost > 1:
            part = self.r.randint(1, cost - 1)
            self.things[lot] = [thing, place, cost - part]
            return "wear", self.at(place, self.pick(LOTS["run"])), f"cr {part} asset:wear {near} > {self.pick(('expense:wear', 'asset:wip:goods'))}"
        if act < 0.5:
            there, new = self.pick(PLACES), f"{thing}-{self.r.randint(100, 199)}"
            self.things[new] = [thing, there, cost]
            money = self.paid(cost, f"cr {cost} asset:plant {near} > asset:plant item={thing} lot={new} place={there}\n")
            return "buy", self.at(place, party=self.pick(PARTIES)), f"{money}item:{thing} 1 held:service lot={lot} > out:sold\nitem:{thing} 1 in:bought lot={new} place={there} > held:service lot={new} place={there}"
        if act < 0.7:
            price, purse = self.r.randint(1, 2 * cost + 9), self.pick(("asset:cash place=treasury", "asset:receivable lot=bill-1"))
            parts = (min(cost, price), f"asset:plant {near} > {purse}"), (price - cost, f"revenue:gain {near} > {purse}"), (cost - price, f"asset:plant {near} > expense:impairment:disposal {near}")
            lines = [f"cr {amount} {line}" for amount, line in parts if amount > 0] + [f"item:{thing} 1 held:service lot={lot} > out:sold"]
            sold = "sell", self.at(place, party=self.pick(PARTIES)), "\n".join(lines)
            if self.r.random() < 0.8:
                return sold
            self.things[lot] = [thing, place, cost]
            return [sold, ("return", sold[1], "\n".join(turned(line) for line in lines))]
        way, word = self.pick((("out:lost", "expense:loss:raid"), ("out:sold", "expense:goods"), ("in:bought", "asset:cash place=treasury"), ("out:given", "expense:aid")))
        money = self.paid(cost, f"cr {cost} asset:plant {near} > {word}\n")
        return "lose", self.at(place, party=self.pick(PARTIES)), f"{money}item:{thing} 1 held:service lot={lot} > {way}"

    def fly(self):
        if self.tours and self.r.random() < 0.4:
            tour = self.pick(sorted(self.tours))
            shell, lot = self.tours.pop(tour)
            busy = f"\ncount 1 memo:open:busy lot={lot} > memo:contra lot={lot}" if lot else ""
            return "close", self.at(lot=tour), f"count 1 memo:open:{shell} > memo:contra{busy}"
        if not self.things:
            return self.launch()
        lot, act = self.pick(sorted(self.things)), self.r.random()
        thing, place, cost = self.things[lot]
        if act < 0.2:
            return "work", self.at(place, lot), f"ms {self.r.randint(1, 9000)} time:available > {self.pick(EFFORT[1:4])}"
        there = self.pick(PLACES)
        if act < 0.4 and there != place:
            self.things[lot][1] = there
            money = self.paid(cost, f"cr {cost} asset:plant item={thing} place={place} > asset:plant item={thing} place={there} allocated\n")
            return "move", self.at(lot=lot), f"{money}item:{thing} 1 held:service place={place} > held:service place={there}"
        shell, tour, named = self.pick(("run", "run", "job")), f"tour-{self.r.randint(1, 99)}", self.r.random() < 0.8
        self.tours[tour] = shell, lot if named else None
        busy = f"\ncount 1 memo:contra lot={lot} > memo:open:busy lot={lot}" if named else ""
        return "begin", self.at(lot=tour), f"count 1 memo:contra > memo:open:{shell}{busy}"

    def swap(self):
        (here, item), there = self.shelf(), self.pick(PLACES)
        held = self.stock[here, item][0] + self.stock[there, item][0]
        if here == there:
            return []
        way = lambda source, target: ("move", self.at(), f"item:{item} {self.r.randint(1, held + 4)} held:free place={source} > held:free place={target}")
        return [way(here, there), way(there, here)] + ([way(here, there)] if self.r.random() < 0.3 else [])

    def work(self):
        lot = self.pick((None, None, *LOTS["job"], *LOTS["run"], *LOTS["trip"]))
        tokens = f"\ntokens {self.r.randint(1, 5000)} operator:budget > operator:spent" if self.r.random() < 0.5 else ""
        guess = f"\ncr {self.r.randint(1, 50)} operator:budget > operator:imputed" if self.r.random() < 0.2 else ""
        return "work", self.at(lot=lot), f"ms {self.r.randint(1, 9000)} time:available > {self.pick(EFFORT[1:])}{tokens}{guess}"

    def purse(self):
        ways = ("asset:cash place=treasury > liability:payable lot=bill-1", "asset:receivable lot=bill-1 > asset:cash place=treasury", "liability:borrowed lot=bill-2 > asset:cash place=treasury",
            "equity:contributed > asset:cash place=treasury", "asset:cash place=treasury > equity:distributed", "revenue:recovery > asset:cash place=treasury",
            "asset:cash place=treasury > expense:tax", "asset:cash place=treasury > expense:labor", "revenue:service > asset:cash place=treasury", "asset:cash place=treasury > asset:plant lot=ship-1",
            "asset:wear lot=ship-1 > expense:wear", "asset:cash place=treasury > asset:plant:building:goods lot=job-3", "expense:labor > asset:cash place=treasury", "asset:cash place=treasury > expense:credit", "asset:receivable lot=bill-1 > expense:credit")
        return "pay", self.at(party=self.pick(PARTIES)), f"cr {self.r.randint(1, 500)} {self.pick(ways)}"

    def wage(self):
        way = self.pick(("asset:cash place=treasury > expense:labor", "asset:cash place=treasury > liability:payable lot=bill-1", "asset:cash place=treasury > asset:restricted", "liability:payable lot=bill-1 > expense:labor",
            "expense:labor > asset:cash place=treasury"))
        return "pay", self.at(party=self.pick(PILOTS[:3])), f"cr {self.r.randint(1, 500)} {way}"

    def lend(self):
        ways = ("asset:cash place=treasury lot=- > asset:lent", "asset:lent > asset:cash place=treasury lot=-", "revenue:interest > asset:cash place=treasury lot=-", "revenue:interest > asset:lent")
        return "lend", self.at(lot=self.pick(LOTS["loan"]), party=self.pick(PILOTS[:2])), f"cr {self.r.randint(1, 300)} {self.pick(ways[:2] * 3 + ways)}"

    def rename(self):
        if self.r.random() < 0.3:
            return "rename", self.at(), f"item:{self.pick(ITEMS)} {self.r.randint(1, 40)} held:transit lot=trip-1 > held:transit lot=trip-2"
        kinds, friend = self.pick(OWED), self.pick(PILOTS[:2])
        side = lambda: f"{self.pick(kinds)} lot={self.pick(LOTS['loan'])} party={friend if self.r.random() < 0.8 else 'vega'}"
        return "rename", self.at(), "\n".join(f"cr {self.r.randint(1, 300)} {side()} > {side()}" for _ in range(self.r.randint(1, 2)))

    def rent(self):
        names, bill = self.r.sample(PURPOSES, self.r.randint(2, 4)), self.r.randint(1, 60)
        word = self.pick(("expense:upkeep", "expense:upkeep", "expense:labor", "expense:fee"))
        about = lambda: self.pick(("", "", "", " place=foundry", " item=ore", " actor=pilot-1"))
        same = about() if self.r.random() < 0.8 else None
        lines = [f"cr {self.r.randint(1, 90)} asset:cash place=treasury > {word} purpose={name}{about() if same is None else same}" for name in names]
        lines += [f"cr {bill} asset:cash place=treasury > expense:tax"] * (self.r.random() < 0.2)
        self.shared.append(lines)
        return "spend", self.at(party="kestrel"), "\n".join(lines)

    def rebate(self):
        if not self.shared:
            return self.rent()
        lines = [turned(line) for line in self.pick(self.shared)]
        return "refund", self.at(party="kestrel"), "\n".join(re.sub(r"^cr (\d+)", lambda found: f"cr {self.r.randint(1, int(found[1]))}", line) for line in lines[:self.r.randint(1, len(lines))])

    def allot(self):
        near, *names = self.r.sample(PURPOSES, self.r.randint(2, 3))
        word = self.pick(("expense:upkeep", "expense:labor"))
        return "divide", self.at(), "\n".join(f"cr {self.r.randint(1, 60)} {word} purpose={near} > {word} purpose={name} allocated" for name in names)

    def hire(self):
        lots = self.r.sample(LOTS["job"] + LOTS["run"], self.r.randint(1, 3))
        lines = [f"cr {self.r.randint(1, 90)} asset:cash place=treasury > asset:wip:labor lot={lot} place=foundry" for lot in lots]
        for lot, line in zip(lots, lines):
            self.jobs[lot] += int(line.split()[1])
        lines += [f"cr {self.r.randint(1, 30)} asset:cash place=treasury > expense:idle purpose={self.pick(PURPOSES)}"] * (self.r.random() < 0.6)
        lines += [f"cr {self.r.randint(1, 40)} asset:cash place=treasury > expense:{word} purpose={self.pick(PURPOSES)}" for word in ("upkeep", "tax") if self.r.random() < 0.3]
        if self.r.random() < 0.4:
            place, item, units, cost = self.pick(PLACES), self.pick(ITEMS), self.r.randint(0, 5), self.r.randint(1, 90)
            self.put(place, item, units, cost)
            lines += [f"cr {cost} asset:cash place=treasury > asset:stock item={item} place={place} lot=-"] + [f"item:{item} {units} in:bought > held:free place={place} lot=-"] * bool(units)
        return "spend", self.at(party="kestrel"), "\n".join(lines)

    def shareout(self):
        place, item = self.shelf()
        names, lots = self.r.sample(PURPOSES, 2), self.r.sample(LOTS["job"] + LOTS["run"], 2)
        jobs, apart, lines = self.r.random() < 0.5, self.r.random() < 0.3, []
        for name, lot in zip(names, lots):
            units, cost = self.take(place, item)
            self.jobs[lot] += cost * jobs
            whose = f" purpose={name}" if apart else f" lot={lot}" if self.r.random() < 0.3 else ""
            lines.append(self.paid(cost, f"cr {cost} asset:stock item={item} lot=- > {f'asset:wip:goods lot={lot}' if jobs else f'expense:fuel item={item} purpose={name}'} allocated"))
            lines.append(f"item:{item} {units} held:free lot=- > {f'out:spent lot={lot}' if jobs else f'out:used{whose}'}")
        return "use", self.at(place), "\n".join(line for line in lines if line)

    def results(self):
        way = self.pick(("outcome:measured > outcome:achieved", "outcome:measured > outcome:claimed", "outcome:claimed > outcome:achieved"))
        return "achieve", self.at(), f"metric:{self.pick(METRICS)} {self.r.randint(1, 9)} {way}"

    def register(self):
        account = self.pick(("memo:committed", "memo:committed", "memo:promised", "memo:claimed", "memo:exposed", "memo:claimed:pledge", "memo:exposed:pledge"))
        way = self.pick((f"memo:contra > {account}", f"memo:contra > {account}", f"{account} > memo:contra"))
        return "promise", self.at(lot=self.pick(LOTS["loan"]), party=self.pick(("vega", *PILOTS[:2]))), f"cr {self.r.randint(1, 400)} {way}"

    def kept(self):
        place, item, units, cost, lot, spent = self.pick(PLACES), self.pick(ITEMS), self.r.randint(1, 40), self.r.randint(1, 400), self.pick(LOTS["job"]), self.r.randint(1, 200)
        self.put(place, item, units, cost)
        self.jobs[lot] += spent
        goods = f"cr {cost} equity:opening > asset:stock item={item}\nitem:{item} {units} in:opening > held:free"
        return self.pick((goods, f"cr {spent} equity:opening > asset:wip:goods lot={lot}", f"{goods}\ncr {spent} equity:opening > asset:wip:goods lot={lot}"))

    def shell(self):
        lot = self.pick(LOTS["job"][2:] + LOTS["run"][1:])
        way = f"memo:open:{'job' if lot.startswith('job') else 'run'}"
        return "begin", self.at(lot=lot), f"count 1 {self.pick((f'memo:contra > {way}', f'memo:contra > {way}', f'{way} > memo:contra'))}"

    def custody(self):
        return "store", self.at(party="guest"), f"item:{self.pick(ITEMS)} {self.r.randint(1, 9)} custody:owner > held:custody"

    def strange(self):
        group, unit = self.pick(((MONEY, "cr"), (GOODS, f"item:{self.pick(ITEMS)}"), (EFFORT, "ms")))
        side = lambda: f"{self.pick(group)} place={self.pick(PLACES)} item={self.pick(ITEMS)} lot={self.pick((*LOTS['job'], *LOTS['run'], '-'))} purpose={self.pick(PURPOSES)}"
        lines = [f"{unit} {self.r.randint(1, 60)} {side()} > {side()}" for _ in range(self.r.randint(1, 4))]
        return "odd", self.at(), "\n".join(lines)

    def receipt(self, name):
        known = [key for key, left in self.receipts.items() if left]
        if known and self.r.random() < 0.5:
            key = self.pick(known)
            part = self.r.randint(1, self.receipts[key])
            self.receipts[key] -= part
            way = f"{self.pick(('revenue:service', 'revenue:goods'))} > equity:unidentified" if key.startswith("gift") else f"equity:unidentified > {self.pick(('expense:fuel', 'asset:stock item=fuel'))}"
            return "clear", self.at(), f"cr {part} {way} clears={key}:0"
        amount = self.r.randint(1, 200)
        self.receipts[name] = amount
        return "gap", self.at(), f"cr {amount} equity:unidentified > asset:cash place=treasury" if name.startswith("gift") else f"cr {amount} asset:cash place=treasury > equity:unidentified"


ACTS = ("buy", "buy", "barter", "launch", "launch", "retire", "berth", "fly", "fly", "gain", "bill", "carry", "carry", "depart", "arrive", "feed", "feed", "burn", "pay", "make", "make", "scrap", "sell", "sell", "resell", "lose", "found", "refund", "refund", "swap", "swap", "reserve", "reserve", "earmark", "hand", "hand", "work", "work",
    "work", "purse", "purse", "wage", "wage", "wage", "results", "results", "register", "shell", "custody", "receipt", "lend", "lend", "lend", "rename")


DEBTS = ("lend", "lend", "lend", "rename", "purse", "wage")
HARMS = ("buy", "buy", "buy", "bill", "gain", "carry", "sell", "sell", "sell", "resell", "feed", "burn", "make", "scrap", "launch", "retire", "berth", "work", "results", "refund", "purse", "spoil", "spoil", "mark", "mark", "regain", "trust", "forgive", "forgive", "lacks", "lacks", "owe", "owe")
TRADES = ("buy", "sell", "sell", "sell", "resell", "berth", "burn", "work", "results")
SHARES = ("buy", "buy", "rent", "rent", "rent", "rebate", "allot", "hire", "hire", "shareout", "shareout", "make", "make", "feed", "burn", "carry", "sell", "sell", "sell", "lose", "scrap", "refund", "launch", "retire", "fly", "work", "results")
SAID = ("receipt", "lacks")


def distinct(row):
    row["moves"] = [move for move, cells in zip(row["moves"], Entry(row).moves) if cells.source != cells.target]
    return row["moves"]


def back(entry, r):
    flips = []
    for move in entry["moves"]:
        if r.random() < 0.7:
            amount = int(move["amount"]) if r.random() < 0.6 else r.randint(1, int(move["amount"]))
            flips.append({**move, "amount": str(amount), "from": move["to"], "to": move["from"]})
    return flips


def corrected(journal, world, stop):
    r = world.r
    for row in list(journal.rows):
        safe = not any("unidentified" in side["account"] for move in row["moves"] for side in (move["from"], move["to"]))
        if row["effectiveMs"] is None or not safe or r.random() > 0.12:
            continue
        for turn in range(r.randint(1, 2)):
            journal.add(f"{row['id']}{r.choice(('/r', '-again-'))}{turn + 2}", 1, row["kind"], world.at(), "cr 1 asset:cash > expense:fee", corrects=row["id"] if turn == 0 else journal.rows[-1]["id"], evidence=r.random() < 0.7)
            new = journal.rows[-1]
            new["effectiveMs"], new["observedMs"] = row["effectiveMs"], row["effectiveMs"]
            new["admittedMs"] = str(max(int(row["admittedMs"]), int(r.randint(0, stop + 8) * 3_600_000)))
            new["moves"] = back(row, r) + (new["moves"] if r.random() < 0.3 else [])
            if not distinct(new):
                journal.rows.pop()
                break
            row = new


def dealt(row):
    ways = {(move["from"]["account"], move["to"]["account"]): move for move in row["moves"]}
    goods = next((move for (_, far), move in ways.items() if far in ("out:sold", "out:given") and move["unit"].startswith("item:")), None)
    price = next((move for (near, far), move in ways.items() if near == "revenue:goods" and far in ("asset:cash", "asset:receivable")), None)
    cost = next((move for (near, far), move in ways.items() if near == "asset:stock" and far in ("expense:goods", "expense:aid")), None)
    return (goods, price, cost) if goods and goods["from"]["account"] == "held:free" and (price or goods["to"]["account"] == "out:given") else None


def undone(seed, journal):
    r, fixed = random.Random(f"undo {seed}"), {row["corrects"] for row in journal.rows}
    deals = [row for row in journal.rows if not row["corrects"] and row["id"] not in fixed and row["effectiveMs"] is not None and dealt(row)]
    deals = [row for row in deals if r.random() < 0.4] if r.random() < 0.6 else []
    alike = lambda one, other: dealt(one)[0]["unit"] == dealt(other)[0]["unit"] and all(one["at"].get(name) == other["at"].get(name) for name in ("party", "place"))
    while deals:
        first = deals.pop(0)
        group = [first] + [row for row in deals if alike(first, row)][:r.choice((0, 0, 1))]
        deals = [row for row in deals if row not in group]
        name, shown = f"back-{len(journal.rows)}", r.random() < 0.6
        when = max(int(row["effectiveMs"]) for row in group) + r.choice((0, 1, 5, 20)) * 3_600_000
        known, moves, owed = max(when, *(int(row["admittedMs"]) for row in group)), [], 0
        far = lambda account, lot, **more: {"account": account, "place": first["at"].get("place"), "lot": lot, **more}
        item, basis = dealt(first)[0]["unit"].removeprefix("item:"), "observed" if shown else "asserted"
        step = lambda amount, near, to, how="observed", unit="cr": [{"unit": unit, "amount": str(amount), "from": near, "to": to, "basis": how, "clears": None}] * (amount > 0)
        purse, again = {"account": "asset:cash", "place": "treasury", "lot": None}, []
        for row in group:
            goods, price, cost = dealt(row)
            units, lot = int(goods["amount"]), row["id"]
            part = units if r.random() < 0.6 else r.randint(1, units)
            of = lambda move: (2 * int(move["amount"]) * part + units) // (2 * units) if move else 0
            shelf, kept = far("asset:stock", None, item=item), far("asset:stock", lot, item=item)
            fix = (step(of(price), price["to"], price["from"]) if price else []) + (step(of(cost), cost["to"], cost["from"], "allocated") if cost else [])
            fix += step(part, goods["to"], goods["from"], unit=goods["unit"]) + (step(of(price), far("liability:borrowed", lot), price["to"]) if price else [])
            fix += step(of(cost), shelf, kept, "allocated") + step(part, far("held:free", None), far("held:away", lot), unit=goods["unit"])
            again.append({**row, "id": f"{lot}/r2", "observedMs": row["effectiveMs"], "admittedMs": str(known), "revision": 2, "corrects": lot, "evidence": [name] + [f"receipt-{name}"] * shown, "moves": fix})
            moves += step(of(cost), kept, shelf, "allocated") + step(part, far("held:away", lot), far("held:free", None), basis, goods["unit"])
            owed += of(price)
            debts = [(of(price), far("liability:borrowed", lot))] if price else []
            moves += [{"unit": "cr", "amount": str(amount), "from": purse, "to": debt, "basis": basis, "clears": None} for amount, debt in debts if amount]
        paid = r.choice((owed, r.randint(0, 2 * owed + 9)))
        left = max(owed - paid, 0)
        for move in [move for move in moves if move["to"]["account"] == "liability:borrowed"]:
            less = min(left, int(move["amount"]))
            left -= less
            move["amount"] = str(int(move["amount"]) - less)
            moves += step(less, far(r.choice(("revenue:gain", "revenue:gain", "equity:contributed")), None, item=item), move["to"], basis)
        moves += step(max(paid - owed, 0), purse, far("expense:other", None, item=item), basis)
        journal.rows += again
        at = {**first["at"], "purpose": r.choice((first["at"].get("purpose"), *PURPOSES[:4], None)), "lot": None}
        journal.rows.append({**first, "id": name, "kind": "buy", "effectiveMs": str(when), "observedMs": str(when), "admittedMs": str(known), "evidence": [f"receipt-{name}"] * shown, "at": at,
            "moves": [move for move in moves if int(move["amount"])]})


def named(journal, hour, r):
    sides = [(move["unit"], {"account": move[side]["account"], **{name: move[side].get(name, row["at"].get(name)) for name in MARKS}}) for row in journal.rows for move in row["moves"] for side in ("from", "to")]
    out = Journal()
    out.add("names", hour, "name", "", "cr 1 asset:cash > expense:fee")
    out.rows[0]["moves"] = [{"unit": unit, "amount": "1", "from": side, "to": {**side, **{name: "last" for name in MARKS if name != "item"}}, "basis": "observed", "clears": None} for unit, side in r.sample(sides, len(sides))]
    distinct(out.rows[0])
    out.rows += journal.rows
    return out


def early(r, period):
    stop = int(period["fromMs"]) + r.choice((5, 20, 40)) * 3_600_000
    period.update(toMs=str(stop), knownByMs=str(stop + r.choice((10, 40, 90)) * 3_600_000))


def slower(seed, journal, rules):
    r = random.Random(f"weeks {seed}")
    if r.random() < 0.6:
        return early(r, rules["period"]) if r.random() < 0.5 else None
    times = [(row, key) for row in journal.rows for key in ("effectiveMs", "observedMs", "admittedMs")] + [(row, "atMs") for row in rules["quotes"]]
    times += [(row, key) for one in rules["purposes"] for row in one["revisions"] for key in ("effectiveMs", "admittedMs")]
    for row, key in times:
        row[key] = row[key] if row[key] is None else str(int(row[key]) * 10)
    events = {}
    for row in journal.rows:
        events[row["id"]] = events.get(row["corrects"], row["id"])
    unknown = {events[row["id"]] for row in journal.rows for move in row["moves"] for side in ("from", "to") if "unidentified" in move[side]["account"]}
    waits = {name: r.choice((0, 0, 100, 300)) * 3_600_000 * (name not in unknown) for name in sorted(set(events.values()))}
    for row in journal.rows:
        row["admittedMs"] = row["admittedMs"] and str(int(row["admittedMs"]) + waits[events[row["id"]]])
    start, length, lag = (r.choice(hours) * 3_600_000 for hours in ((300, 600, 800), (24, 100, 200, 400), (0, 0, 10, 50)))
    rules["period"] = {"fromMs": str(start), "toMs": str(start + length), "knownByMs": str(start + length + lag)}
    if r.random() < 0.5:
        rules["prior"] = {"fromMs": str(max(start - length, 0)), "toMs": str(start), "knownByMs": str(start + r.choice((0, 5, 80)) * 3_600_000)}


def repeated(seed, journal):
    r, copies = random.Random(f"again {seed}"), 0
    sides = lambda row: [side for move in row["moves"] for side in (move["from"], move["to"])]
    plain = lambda row: row["evidence"] and not any(side["account"] == "equity:unidentified" for side in sides(row)) and not any(move["clears"] for move in row["moves"])
    for row in [row for row in journal.rows if not row["corrects"] and plain(row) and r.random() < 0.08] if r.random() < 0.6 else ():
        for turn in range(r.choice((1, 1, 2))):
            time, known = int(row["effectiveMs"] or row["admittedMs"]), int(row["admittedMs"])
            wait = r.choice((0, 0, 60_000, 3_600_000, 90_000_000, 700_000_000, -7_200_000))
            when, seen, purpose = str(max(time + wait, 0)), str(max(known + wait, 0)), r.choice((None, None, "selling", "upkeep"))
            swap = lambda side: {**side, "purpose": purpose} if purpose and "purpose" in side else side
            journal.rows.append({**row, "id": f"twin-{copies}", "effectiveMs": None if r.random() < 0.1 else when, "observedMs": seen, "admittedMs": seen, "at": swap({"purpose": None, **row["at"]}),
                "moves": [{**move, "from": swap(move["from"]), "to": swap(move["to"])} for move in row["moves"]]})
            copies += 1
            if not distinct(journal.rows[-1]):
                journal.rows.pop()


def wanted(seed, rules):
    r, stop = random.Random(f"wanted {seed}"), int(rules["period"]["toMs"]) // 3_600_000
    bids = [(item, place, "bid", r.randint(5, 90), r.randint(1, 60), hour) for item in ITEMS for place in PLACES for hour in range(r.randint(0, 20), stop, r.choice((15, 30)))]
    asks = [(item, place, "ask", r.randint(5, 90), r.randint(1, 60), hour) for item in ITEMS for place in PLACES for hour in range(r.randint(0, 40), stop, 40)] if r.random() < 0.3 else []
    rules["quotes"] += policy([], quotes=bids + asks)["quotes"]


def lockers(seed, rules):
    r = random.Random(f"lockers {seed}")
    for row in rules["places"] if r.random() < 0.6 else ():
        row["parent"] = r.choice((None, None, *PILOTS[:3], "pilot-9"))
    if r.random() < 0.3:
        rules["places"].append({"id": r.choice(PILOTS[:3]), "parent": "aurora", "kind": "ship"})
    if r.random() < 0.3:
        rules["parties"].append({"id": "pilot-9", "kind": "member"})


def docked(seed, journal, rules):
    r = random.Random(f"docked {seed}")
    if r.random() < 0.5:
        return
    (ship, store, *ports), events, harbour = r.sample(PLACES, 4), {}, {}
    for row in rules["places"]:
        row.update({ship: {"kind": "ship", "parent": None}, store: {"kind": "storage", "parent": r.choice((*ports, None))}}.get(row["id"], {}))
    for row in journal.rows:
        events[row["id"]] = events.get(row["corrects"], row["id"])
        if row["at"].get("place") != ship:
            continue
        kept = lambda account: account.startswith(("asset:", "held:", "in:", "out:", *["expense:"] * (r.random() < 0.3)))
        for move in row["moves"]:
            for side in (move["from"], move["to"]):
                if "place" not in side and kept(side["account"]):
                    side["place"] = ship
        row["at"] = {**row["at"], "place": harbour.setdefault(events[row["id"]], r.choice((*ports, *ports, ship, None)))}


def guarded(seed, journal, rules):
    r = random.Random(f"guarded {seed}")
    for row in rules["purposes"]:
        row["aim"] = "defend" if r.random() < 0.4 else row["aim"]
    for row in journal.rows:
        lost = [move for move in row["moves"] if move["to"]["account"] == "out:lost" and r.random() < 0.4]
        row["moves"] += [{**move, "unit": move["unit"].replace("item:", "unpriced:"), "amount": str(r.randint(1, int(move["amount"]))), "basis": "allocated"} for move in lost]
    ends = [int(rules["period"][key]) // 3_600_000 for key in ("fromMs", "toMs")]
    rules["quotes"] += policy([], quotes=[(item, r.choice(PLACES), "ask", r.randint(1, 60), r.choice((1, 5, 20, 400)), max(end - r.randint(0, 30), 0)) for item in ITEMS + THINGS for end in ends if r.random() < 0.5])["quotes"]
    if r.random() < 0.5:
        return
    rules["places"].append({"id": "ring", "parent": None, "kind": "system"})
    for row in r.sample(rules["places"][:-1], 3):
        row["parent"] = row["parent"] or "ring"
    for row in journal.rows:
        for move in row["moves"]:
            if move["to"]["account"].startswith(("expense:loss", "time:")) and r.random() < 0.3:
                move["to"]["place"] = r.choice(("ring", None))


def book(seed, size=60, only=None, weeks=True):
    world, journal = World(seed), Journal()
    r, stop = world.r, 100
    start, hour = r.choice((0, 0, 30, 60)), 0
    journal.add("a-start", 0, "open", "", "cr 5000 equity:opening > asset:cash place=treasury\ncr 900 equity:opening > asset:stock place=aurora item=fuel\nitem:fuel 90 in:opening place=aurora > held:free place=aurora")
    world.put("aurora", "fuel", 90, 900)
    for number in range(r.choice((0, 0, 1, 2))):
        journal.add(f"a-start-{number}", 0, "open", world.at(world.pick(PLACES)), world.kept())
    acts = only or ACTS + tuple(r.sample(ACTS, 5)) * 6
    for number in range(size):
        hour += r.choice((0, 0, 0, 1, 2, 5))
        act = "strange" if r.random() < world.odd else r.choice(acts)
        name = f"{r.choice(('gift', 'loan')) if act == 'receipt' else act}-{r.randint(100, 999)}-{number}"
        made = getattr(world, act)(*[name] * (act in SAID))
        for part, (kind, at, moves) in enumerate(made if isinstance(made, list) else [made]):
            undated = act not in SAID and r.random() < 0.03
            journal.add(f"{name}-{part}" if part else name, None if undated else hour, kind, at, moves, known=hour + r.choice((0, 0, 0, 3, 40)) if act not in SAID else hour,
                evidence=r.random() < 0.9)
            if not distinct(journal.rows[-1]):
                journal.rows.pop()
    corrected(journal, world, stop)
    undone(seed, journal)
    revisions = lambda: [(r.choice((0, 0, 20)), None, "active", r.choice((None, 500, 5000)), r.choice(PILOTS[:3]))] + [(40, 45, r.choice(("active", "paused", "closed")), 9000, r.choice(PILOTS[:3]))] * (r.random() < 0.4)
    goals = lambda: [(metric, r.choice((0, 1, 2, 9))) for metric in METRICS if r.random() < 0.5]
    rules = policy([purpose("trading", None, "earn", goals=goals(), revisions=revisions()), purpose("mining", "trading", goals=goals(), revisions=revisions()), purpose("hauling", "trading", "move"),
        purpose("selling", "trading", "earn", revisions=revisions()), purpose("upkeep", None, "support", goals=[("visits", 5)])], start=start, stop=stop, known=r.choice((stop, stop + 5, stop + 60)))
    for row in rules["purposes"]:
        row["level"] = r.choice(LEVELS)
    rules["pools"] = r.choice(("place", "place", "entity"))
    if r.random() < 0.6:
        rules["limits"] = {"idleMs": str(r.choice((1, 3)) * 24 * 3_600_000)}
    for row in rules["parties"]:
        row["kind"] = r.choice(("independent", "independent", "related", "unknown"))
    offers = lambda: [(item, r.choice(PLACES), r.choice(("ask", "bid")), r.randint(0, 60), r.randint(1, 40), r.randint(0, stop)) for item in ITEMS + THINGS for _ in range(r.randint(0, 3))]
    rules["quotes"] = policy([], quotes=offers() if r.random() < 0.8 else [])["quotes"]
    if weeks:
        slower(seed, journal, rules)
    repeated(seed, journal)
    lockers(seed, rules)
    docked(seed, journal, rules)
    return journal, rules
