"""Make random books of the faction Lantern: trips, jobs and trade that fit together, mixed with gaps, late, undated and corrected entries and moves that make no sense."""

import random
from collections import Counter, defaultdict

from flow_journals import HOUR, Journal, back, dims, move, policy, purpose
from flow_twin import CHART, Cell, moves

PLACES, ITEMS, KINDS = ("aurora", "borealis", "quarry", "foundry"), ("fuel", "ore", "plates", "water"), ("hauler", "miner")
JOBS, PARTIES = ("mining", "hauling", "selling", "upkeep", "side-job"), ("vega", "kestrel")
CASH, GAPS = "asset:cash place=treasury", ("equity:unidentified", "in:found", "out:missing")
PAIRS = (f"equity:contributed > {CASH}", f"{CASH} > equity:distributed", f"liability:borrowed lot=loan-1 > {CASH}", f"{CASH} > liability:borrowed lot=loan-1", f"revenue:grant > {CASH}",
    f"{CASH} > asset:lent lot=loan-2", f"asset:lent lot=loan-2 > {CASH}", f"{CASH} > asset:advance lot=bill-2", f"{CASH} > asset:right lot=berth-1", "asset:right lot=berth-1 > expense:upkeep",
    f"revenue:service > asset:receivable lot=bill-1", f"asset:receivable lot=bill-1 > {CASH}", "asset:receivable lot=bill-1 > expense:credit", f"{CASH} > asset:restricted place=treasury lot=bid-1",
    f"asset:restricted place=treasury lot=bid-1 > {CASH}", f"liability:unearned lot=bill-3 > {CASH}", "revenue:service:berth > liability:unearned lot=bill-3", f"{CASH} > asset:cash place=aurora",
    f"asset:cash place=aurora > {CASH}", "liability:payable lot=bill-1 > expense:upkeep", f"{CASH} > liability:payable lot=bill-1", "liability:declared > equity:distributed",
    f"{CASH} > liability:declared", f"revenue:goods item=water > {CASH}", f"{CASH} > revenue:service", "revenue:recovery > asset:receivable lot=claim-1", f"revenue:gain > {CASH}")
COSTS = ("fuel", "fee", "upkeep", "tax", "interest", "penalty:late", "aid", "labor", "loss:storm", "other")
FATES = (("supplies", "used"), ("fuel", "used"), ("waste", "used"), ("loss:leak", "lost"), ("aid", "given"), ("shrinkage", "missing"))
MARKS = ("bid", "ask", "contract", "claim", "reserve", "custody", "uncertain", "unresolved")
STATES = ("work", "work", "travel", "wait", "idle", "offline")


class World:
    def __init__(self, seed, scale=1_000_003):
        self.r, self.scale, self.book, self.hour = random.Random(seed), scale, Journal(), 0
        self.held, self.count, self.works, self.sales, self.gaps, self.net = Counter(), Counter(), {}, [], [], {}
        self.odd, self.pace = self.r.choice((0, 0, .05, .3)), self.r.choice(((0, 0, 1, 1, 2, 5),) * 4 + ((0,) * 9 + (1,),))

    def pick(self, options):
        return self.r.choice(tuple(options))

    def often(self, chance):
        return self.r.random() < chance

    def size(self, most):
        return self.r.randint(1, most * self.scale)

    def part(self, whole):
        return self.size(20) if whole <= 0 or self.often(.03) else whole if self.often(.3) else self.r.randint(1, whole)

    def name(self, word):
        self.count[word] += 1
        return f"{word}-{self.count[word]}"

    def at(self, place=None, **more):
        words = {"place": place, "purpose": self.pick((*JOBS, None)), "actor": self.pick(("pilot-1", "pilot-2", None)), **more}
        return " ".join(f"{name}={word}" for name, word in words.items() if word)

    def has(self, unit, account, place=None, item=None, lot=None):
        return self.held[Cell(unit, account, place, item, lot, None, None, None)]

    def note(self, row):
        for amount, near, far, _ in moves(row):
            self.held[near._replace(purpose=None, actor=None, party=None)] -= amount
            self.held[far._replace(purpose=None, actor=None, party=None)] += amount
        return row

    def say(self, kind, at, *lines):
        lines = [line for line in lines if line and line.split()[1] != "0" and len(set(moves({"at": dims(at.split()), "moves": [move(line)]})[0][1:3])) == 2]
        if lines:
            self.hour += self.pick(self.pace)
            hour = None if self.often(.01) else max(self.hour - self.r.randint(1, 40), 0) if self.often(.04) and "clears=" not in str(lines) else self.hour
            return self.note(self.book.add(f"{kind}-{len(self.book.rows) + 1}", hour, at, *lines, kind=kind, known=self.hour))

    def shelf(self):
        full = [(cell.place, cell.unit[5:]) for cell, units in self.held.items() if cell.account == "held:free" and cell.unit[5:] in ITEMS and cell.unit.startswith("item:") and units > 0]
        return self.pick(full) if full and self.often(.97) else (self.pick(PLACES), self.pick(ITEMS))

    def lift(self, place, item):
        there, worth = self.has(f"item:{item}", "held:free", place), self.has("cr", "asset:stock", place, item)
        units = self.part(there)
        return units, max(worth, 0) if units >= there else max(worth, 0) * units // there

    def buy(self):
        place, item, units, own = self.pick(PLACES), self.pick(ITEMS), self.size(60), self.often(.1) and self.name("set")
        payer = self.pick((CASH, CASH, "liability:payable lot=bill-1", "asset:advance lot=bill-2", "asset:restricted place=treasury lot=bid-1"))
        lot, shelf, blank = f" lot={own}" * bool(own), "held:reserved" if own else "held:free", self.often(.2) and self.pick((units, self.r.randint(1, units)))
        self.say("buy", self.at(place, party=self.pick(PARTIES)), blank != units and f"cr {self.size(900)} {payer} > asset:stock item={item}{lot}", f"item:{item} {units} in:bought > {shelf}{lot}",
            blank and f"unpriced:{item} {blank} in:bought > {shelf}{lot}", self.often(.3) and f"cr {self.size(40)} {CASH} > {self.pick(('expense:fee', f'asset:stock item={item}{lot}'))}")

    def unbuy(self):
        place, item = self.shelf()
        units, cost = self.lift(place, item)
        self.say("return", self.at(place, party="vega"), f"cr {cost} asset:stock item={item} > {CASH}", f"item:{item} {units} held:free > in:bought")

    def sell(self):
        place, item = self.shelf()
        lines = []
        for item in sorted({item, self.pick(ITEMS)}) if self.often(.2) else [item]:
            units, cost = self.lift(place, item)
            blank = max(self.has(f"unpriced:{item}", "held:free", place), 0) * units // max(self.has(f"item:{item}", "held:free", place), 1)
            lines += [f"cr {self.size(900)} revenue:goods item={item} > {self.pick((CASH, 'asset:receivable lot=bill-1'))}", f"cr {cost} asset:stock item={item} > expense:goods item={item}",
                f"item:{item} {units} held:free > out:sold", f"unpriced:{item} {min(blank, units)} held:free > out:sold"]
        self.sales.append(self.say("sell", self.at(place, party=self.pick(PARTIES)), *sorted(lines)))

    def unsell(self):
        if self.sales:
            row, share = self.pick(self.sales), self.pick((1, 1, 2, 3))
            at = " ".join(f"{name}={word}" for name, word in row["at"].items())
            words = lambda side: " ".join(word if name == "account" else f"{name}={word or '-'}" for name, word in side.items())
            self.say("sale-back", at, *(f"{one['unit']} {int(one['amount']) // share} {words(one['to'])} > {words(one['from'])}" for one in row["moves"]))

    def gain(self):
        place, item, units = self.pick(PLACES), self.pick(ITEMS), self.size(40)
        how = self.pick(("mined", "looted", "salvaged", "given"))
        self.say("gain", self.at(place), f"item:{item} {units} in:{how} > held:free", self.often(.4) and f"unpriced:{item} {self.r.randint(1, units)} in:{how} > held:free")

    def carry(self):
        place, item = self.shelf()
        (units, cost), there = self.lift(place, item), self.pick(PLACES)
        self.say("move", self.at(), f"cr {cost} asset:stock item={item} place={place} > asset:stock item={item} place={there}", f"item:{item} {units} held:free place={place} > held:free place={there}",
            self.often(.4) and f"cr {self.size(30)} {CASH} > asset:stock item={item} place={there}")

    def use(self):
        place, item = self.shelf()
        (units, cost), (word, fate) = self.lift(place, item), self.pick(FATES)
        lot = self.pick(("", "", *(f" lot={lot}" for lot in self.works)))
        self.say("use", self.at(place), f"cr {cost} asset:stock item={item} > expense:{word}{lot}", f"item:{item} {units} held:free > out:{fate}{lot if fate != 'missing' else ''}")

    def spend(self):
        word, lot = self.pick(COSTS), self.pick(("", "", " lot=bill-4", *(f" lot={lot}" for lot in self.works)))
        lines = [f"cr {self.size(200)} {CASH} > expense:{word}{lot if word != 'interest' else ''} purpose={job}" for job in self.r.sample(JOBS, self.pick((1, 1, 1, 2)))]
        self.say("spend", self.at(self.pick(PLACES)), *(back(line) if self.often(.15) else line for line in lines))

    def pay(self):
        self.say("money", self.at(party=self.pick(PARTIES)), f"cr {self.size(500)} {self.pick(PAIRS)}")

    def begin(self):
        kind = self.pick(("run", "run", "job", "build", "parcel"))
        lot, place = self.name(kind), self.pick(PLACES)
        ship = self.pick(("ship:1", "hauler-2", None)) if kind == "run" else None
        work = {"kind": kind, "place": place, "job": self.pick((*JOBS, None)), "ship": ship, "marked": self.often(.8), "cargo": self.pick(("asset:stock", "pot")),
            "hold": "held:transit", "pot": "asset:plant:building" if kind == "build" else "asset:wip"}
        self.works[lot] = work
        self.say("begin", self.on(lot), work["marked"] and f"count 1 memo:contra > memo:open:{kind}", ship and f"count 1 memo:contra lot={ship} > memo:open:busy lot={ship}")

    def on(self, lot, place=None, **more):
        work = self.works[lot]
        return self.at(place or work["place"], lot=lot, **{"purpose": work["job"], **more} if self.often(.9) else more)

    def work(self):
        if not self.works or len(self.works) < 4 and self.often(.2):
            return self.begin()
        lot = self.pick(self.works)
        self.pick((self.load, self.load, self.refuel, self.fee, self.dig, self.peddle, self.raid, self.serve, self.land, self.land, self.finish))(lot, self.works[lot])

    def cargo(self, work, lot, item):
        return ("asset:stock", f"asset:stock item={item} place=-") if work["cargo"] == "asset:stock" else (f"{work['pot']}:goods", f"{work['pot']}:goods")

    def aboard(self, lot, work):
        full = [cell.unit[5:] for cell, units in self.held.items() if cell.account == work["hold"] and cell.lot == lot and cell.unit.startswith("item:") and units > 0]
        item = self.pick(full or ITEMS)
        there, (account, words) = self.has(f"item:{item}", work["hold"], None, None, lot), self.cargo(work, lot, item)
        worth = self.has("cr", account, None, item, lot) if account == "asset:stock" else self.has("cr", account, work["place"], None, lot)
        units = self.part(there)
        return item, units, max(worth, 0) if units >= there else max(worth, 0) * units // there, words

    def load(self, lot, work):
        place, item = self.shelf()
        units, cost = self.lift(place, item)
        words = self.cargo(work, lot, item)[1]
        near = f" place={work['place']}" if words.endswith(":goods") else ""
        self.say("load", self.on(lot, place), f"cr {cost} asset:stock item={item} lot=- > {words}{near}", f"item:{item} {units} held:free lot=- > {work['hold']} place=-")

    def refuel(self, lot, work):
        target = self.pick((f"{work['pot']}:fuel place={work['place']}", "expense:fuel"))
        if self.often(.5):
            return self.say("fuel", self.on(lot), f"cr {self.size(90)} {CASH} > {target}")
        place, item = self.shelf()
        units, cost = self.lift(place, item)
        self.say("fuel", self.on(lot, place), f"cr {cost} asset:stock item={item} lot=- > {target}", f"item:{item} {units} held:free lot=- > out:used")

    def fee(self, lot, work):
        line = f"cr {self.size(60)} {self.pick((CASH, 'liability:payable lot=bill-1'))} > {self.pick((work['pot'], 'expense'))}:{self.pick(('fee', 'labor', 'upkeep'))}"
        self.say("fee", self.on(lot), back(line) if self.often(.1) else line)

    def dig(self, lot, work):
        item, units, account = self.pick(ITEMS), self.size(50), self.pick((f"{work['hold']} place=-", "held:free lot=-"))
        self.say("dig", self.on(lot), f"item:{item} {units} in:{self.pick(('mined', 'looted'))} > {account}", self.often(.2) and f"unpriced:{item} {self.r.randint(1, units)} in:mined > {account}")

    def serve(self, lot, work):
        self.say("earn", self.on(lot, self.pick(PLACES), party=self.pick(PARTIES)), f"cr {self.size(300)} revenue:{self.pick(('service', 'service:freight', 'grant'))} > {CASH}")

    def peddle(self, lot, work):
        item, units, cost, words = self.aboard(lot, work)
        near = f" place={work['place']}" if words.endswith(":goods") else ""
        self.say("sell", self.on(lot, self.pick(PLACES)), f"cr {self.size(900)} revenue:goods item={item} > {CASH}", f"cr {cost} {words}{near} > expense:goods item={item}", f"item:{item} {units} {work['hold']} place=- > out:sold")

    def raid(self, lot, work):
        if self.often(.5):
            return None
        item, units, cost, words = self.aboard(lot, work)
        self.say("lose", self.on(lot), f"cr {cost} {words} > expense:{self.pick(('loss:pirates', 'loss', 'shrinkage', 'waste'))} item={item}", f"item:{item} {units} {work['hold']} place=- > out:lost", self.often(.3) and f"cr {self.size(90)} revenue:recovery > {CASH}")

    def land(self, lot, work):
        item, units, cost, words = self.aboard(lot, work)
        place, made, own = self.pick(PLACES), self.pick(ITEMS), f" lot={self.name('set')}" if self.often(.1) else " lot=-"
        near = f" place={work['place']}" if words.endswith(":goods") else ""
        spent = [f"cr {max(self.has('cr', f'{work["pot"]}:{word}', work['place'], None, lot), 0)} {work['pot']}:{word} place={work['place']} > asset:stock item={{}}{own}" for word in ("fuel", "fee", "labor", "upkeep")]
        if work["kind"] in ("job", "build"):
            lines = [f"cr {cost} {words}{near} > asset:stock item={made}{own}", f"item:{item} {units} {work['hold']} place=- > out:spent", f"item:{made} {self.size(30)} in:made > held:{'free' if own == ' lot=-' else 'reserved'}{own}"]
        else:
            made, lines = item, [f"cr {cost} {words}{near} > asset:stock item={item}{own}", f"item:{item} {units} {work['hold']} place=- > held:{'free' if own == ' lot=-' else 'reserved'}{own}"]
        self.say("yield", self.on(lot, place), *lines, *(line.format(made) for line in spent if self.often(.7)))

    def finish(self, lot, work):
        rest = [(cell.account, amount) for cell, amount in self.held.items() if cell.lot == lot and cell.account.startswith(work["pot"]) and amount > 0]
        self.say("end", self.on(lot), *(f"cr {amount} {account} place={work['place']} > expense:{self.pick(('fee', 'waste', 'loss:storm'))}" for account, amount in rest),
            work["marked"] and f"count 1 memo:open:{work['kind']} > memo:contra", work["ship"] and f"count 1 memo:open:busy lot={work['ship']} > memo:contra lot={work['ship']}")
        del self.works[lot]

    def ship(self):
        lot, kind, place, cost = self.pick(("ship:1", "hauler-2", "smelter-3")), self.pick(KINDS), self.pick(PLACES), self.size(5000)
        here = [(cell.place, cell.unit[5:]) for cell, units in self.held.items() if cell.account == "held:service" and cell.lot == lot and units > 0]
        if not here:
            return self.say("ship", self.at(place), f"cr {cost} {self.pick((CASH, 'equity:contributed', 'asset:plant:building:goods lot=build-1'))} > asset:plant lot={lot} item={kind}",
                f"item:{kind} 1 {self.pick(('in:bought', 'in:made', 'in:given'))} > held:service lot={lot}")
        place, kind = self.pick(here)
        there, worth = self.pick(PLACES), max(self.has("cr", "asset:plant", place, kind, lot), 0)
        end, fate = self.pick((("expense:loss:pirates", "lost"), (CASH, "sold"), ("equity:distributed", "given"), ("equity:unidentified", "missing")))
        module, units = self.pick(ITEMS), 0
        units, part = self.lift(place, module)
        self.say("ship", self.at(place), *self.pick((
            (f"cr {worth} asset:plant lot={lot} item={kind} > asset:plant lot={lot} item={kind} place={there}", f"item:{kind} 1 held:service lot={lot} > held:service lot={lot} place={there}"),
            (f"cr {worth} asset:plant lot={lot} item={kind} > {end}", f"item:{kind} 1 held:service lot={lot} > out:{fate}"),
            (f"cr {part} asset:stock item={module} > asset:plant lot={lot} item={module}", f"item:{module} {units} held:free > held:service lot={lot}"),
            (f"cr {self.part(worth)} asset:plant lot={lot} item={kind} > expense:impairment",))))

    def aside(self):
        lot, word = self.pick(("bid-1", "ask-2", "deal-3", "claim-1")), self.pick(MARKS)
        place, item = self.shelf()
        units, cost = self.lift(place, item)
        self.say("aside", self.at(place, lot=lot, party=self.pick((*PARTIES, None))), *self.pick((
            (f"count 1 memo:contra > memo:open:{word}", self.often(.5) and f"cr {self.size(90)} {CASH} > asset:restricted"), (f"count 1 memo:open:{word} > memo:contra",),
            (f"item:{item} {units} held:free lot=- > held:reserved",), (f"item:{item} {self.part(self.has(f'item:{item}', 'held:reserved', place, None, lot))} held:reserved > held:free lot=-",),
            (f"cr {self.size(300)} memo:contra > memo:claimed",), (f"clock {(self.hour + self.r.randint(1, 90)) * HOUR} memo:contra > memo:due",),
            (f"cr {self.size(300)} memo:contra > memo:committed",), (f"cr {self.size(300)} memo:committed > memo:contra",))))

    def gap(self):
        place, item = self.shelf()
        units, cost = self.lift(place, item)
        lot = self.pick((*self.works, None))
        lines = self.pick(((f"cr {self.size(90)} {CASH} > equity:unidentified",), (f"cr {self.size(90)} equity:unidentified > {CASH}",),
            (f"cr {cost} asset:stock item={item} lot=- > equity:unidentified item={item}", f"item:{item} {units} held:free lot=- > out:missing"), (f"item:{item} {units} held:free lot=- > out:missing",),
            (f"cr {self.size(90)} equity:unidentified item={item} > asset:stock item={item} lot=-", f"item:{item} {units} in:found > held:free lot=-"), (f"cr {self.size(50)} asset:wip:fuel > equity:unidentified",),
            (f"cr {self.size(50)} equity:unidentified > asset:receivable lot=bill-1",), (f"item:{item} {units} in:found > held:free lot=-", f"unpriced:{item} {units} in:found > held:free lot=-")))
        self.doubt(self.say("gap", self.at(place, lot=lot), *lines, *(self.pick((str, back))(line) for line in lines[-1:] if self.often(.2))))

    def doubt(self, row):
        for index, one in enumerate(row["moves"] if row else ()):
            sides = [":".join(one[side]["account"].split(":")[:2]) for side in ("from", "to")]
            if one["clears"] is None and (sides[0] in GAPS) != (sides[1] in GAPS):
                self.gaps.append([row, index, int(one["amount"]), sides[1] if sides[1] in GAPS else None, sides[0]])

    def clear(self):
        if not self.gaps:
            return
        row, near = self.pick(self.gaps)[0], self.pick(PLACES)
        lines, whole = [], self.often(.5)
        for gap in [gap for gap in self.gaps if gap[0] is row and (whole or self.often(.6))]:
            _, index, left, missing, found = gap
            unit, item = row["moves"][index]["unit"], self.pick(ITEMS)
            amount = left if whole else self.r.randint(1, left)
            known = self.pick((CASH, CASH, "expense:fee", "expense:loss:thief", f"asset:stock item={item} lot=-", "asset:receivable lot=bill-1", "revenue:service", "asset:wip:fee")) if unit == "cr" else \
                self.pick(("held:free lot=-", f"held:free lot=- place={near}", "out:used", "out:lost", "in:bought", "in:mined"))
            lines.append(f"{unit} {amount} " + (f"{missing} lot=- > {known}" if missing else f"{known} > {found} lot=-") + f" clears={row['id']}:{index}")
            gap[2] -= amount
        self.say("explain", self.at(self.pick(PLACES), lot=self.pick((*self.works, None))), *lines)
        self.gaps = [gap for gap in self.gaps if gap[2] > 0]

    def spell(self):
        lot = self.pick(("ship:1", "hauler-2", "smelter-3", *self.works))
        self.say("work", self.at(self.pick(PLACES)), *(f"ms {self.r.randint(1, 90) * HOUR // 10} time:available > time:{state}{f' lot={lot}' if state != 'offline' else ''}" for state in self.r.sample(STATES, 2)))

    def think(self):
        reached = f"metric:{self.pick(('bars', 'visits'))} {self.r.randint(1, 9)} outcome:measured > outcome:achieved"
        self.say("think", self.at(), f"{self.pick(('tokens', 'micro_usd'))} {self.size(9)} operator:budget > operator:spent", self.often(.5) and reached)
        self.say("guard", self.at(purpose="guarding"), self.often(.5) and f"cr {self.size(9)} {CASH} > expense:upkeep", reached)

    def nonsense(self):
        side = lambda code: f"{code} " + " ".join(f"{name}={self.pick(options)}" for name, mark, options in (("place", "p", PLACES), ("item", "i", ITEMS), ("lot", "l", (*self.works, "ship:1", "set-1", "-")),
            ("purpose", "q", (*JOBS, "-"))) if mark in CHART[code].takes and self.often(.7))
        lines = []
        for _ in range(self.pick((1, 1, 2, 4))):
            unit, group = self.pick((("cr", ("Asset", "Liability", "Equity", "Revenue", "Expense")), (self.pick(("item:", "item:", "unpriced:")) + self.pick(ITEMS), ("Held", "In", "Out"))))
            one, other = self.r.sample([code for code, row in CHART.items() if row.element in group], 2)
            lines.append(f"{unit} {self.size(60)} {side(one)} > {side(other)}")
        self.doubt(self.say("odd", self.at(self.pick(PLACES), lot=self.pick((*self.works, None, None))), *lines))

    def correct(self):
        named = {row["corrects"] for row in self.book.rows}
        old = self.pick([row for row in self.book.rows[-12:] if row["id"] not in named] or [None])
        if not old:
            return
        words = lambda side: " ".join(word if name == "account" else f"{name}={word or '-'}" for name, word in side.items())
        lines = self.net.get(old["id"], [f"{one['unit']} {one['amount']} {words(one['from'])} > {words(one['to'])}" for one in old["moves"]])
        grown = [f"{line.split(' ', 2)[0]} {max(int(int(line.split(' ', 2)[1]) * self.r.uniform(.5, 1.5)), 1)} {line.split(' ', 2)[2]}" for line in lines] if self.often(.6) else []
        at = " ".join(f"{name}={word}" for name, word in old["at"].items() if word)
        when = None if old["effectiveMs"] is None else int(old["effectiveMs"]) // HOUR
        stem, _, tail = old["id"].rpartition("/r")
        name = f"{stem}/r{int(tail) + 1}" if stem else f"{old['id']}/r2"
        self.hour += 1
        name = name if self.often(.7) else f"fix-{len(self.book.rows)}"
        self.net[name] = grown
        if lines:
            self.doubt(self.note(self.book.add(name, when, at, *(back(line) for line in lines), *grown, kind=old["kind"], corrects=old["id"], known=self.hour)))

    def live(self, steps):
        deeds = ((self.buy, 9), (self.sell, 7), (self.work, 28), (self.use, 4), (self.spend, 4), (self.pay, 4), (self.gain, 3), (self.carry, 5), (self.unbuy, 1), (self.unsell, 1), (self.ship, 4), (self.aside, 4),
            (self.gap, 3), (self.clear, 4), (self.spell, 4), (self.think, 2), (self.correct, 3), (self.nonsense, 40 * self.odd))
        self.say("open", "", f"cr {self.size(9000)} equity:opening > {CASH}", *(line for place in PLACES for item in self.r.sample(ITEMS, 2) for line in (
            f"cr {self.size(500)} equity:opening > asset:stock place={place} item={item}", f"item:{item} {self.size(50)} in:opening place={place} > held:free place={place}")))
        self.hour += 1
        for deed in self.r.choices([deed for deed, _ in deeds], [weight for _, weight in deeds], k=steps):
            deed()
        return self

    def rules(self):
        r, last = self.r, max(self.hour, 1)
        start, stop = (0, last) if self.often(.3) else sorted((r.randint(0, last // 2), r.randint(last // 2, last)))
        state = lambda: [(0, "active", r.choice((None, self.size(900)))), *([(last // 2 + 1, r.choice(("closed", "active", "paused")), self.size(400))] if self.often(.4) else [])]
        rows = [purpose("fleet", aim="earn", revisions=state())]
        for name in (*JOBS[:-1], "guarding"):
            goals = [(metric, r.randint(1, 9)) for metric in r.sample(("bars", "visits"), r.choice((0, 0, 1, 2)))]
            rows.append(purpose(name, r.choice((None, rows[-1]["id"], "fleet")), r.choice(("earn", "make", "move", "build", "defend", "support")), r.choice(("standing", "order", "project", "initiative")), goals, state()))
        looks = [r.randint(0, last) for _ in range(3)]
        quotes = [(item, place, side, r.randint(1, 40), self.size(30), r.choice(looks)) for item in ITEMS for place in PLACES for side in ("bid", "ask") for _ in range(r.choice((0, 0, 1, 3)))]
        return policy(*rows, start=start, stop=stop, known=r.randint(stop, last + 9), quotes=quotes, keep=[(item, r.choice(PLACES), self.size(9)) for item in r.sample(ITEMS, 2)], idle=r.choice((None, 6, 24, 99)))


def told_otherwise(made, rules):
    period, hours, corrected = rules["period"], defaultdict(list), {row["corrects"] for row in made.book.rows}
    for row in made.book.rows:
        if int(row["effectiveMs"] or 0) <= int(period["toMs"]) and int(row["admittedMs"] or 0) <= int(period["knownByMs"]):
            alone = row["effectiveMs"] and row["admittedMs"] and not row["corrects"] and row["id"] not in corrected and not any(move["clears"] for move in row["moves"])
            wrong = [{**move, "amount": str(2 * int(move["amount"]) + 1)} for move in row["moves"]]
            right = [{**move, "from": move["to"], "to": move["from"]} for move in wrong] + row["moves"]
            hours[row["effectiveMs"]] += [{**row, "moves": wrong}, {**row, "id": f"{row['id']}/r2", "revision": 2, "corrects": row["id"], "moves": right}] if alone and made.often(.3) else [row]
    size = sum(map(len, hours.values()))
    spots, other = iter(made.r.sample(range(size), size)), Journal()
    other.rows = [row for _, row in sorted(pair for group in hours.values() for pair in zip(sorted(next(spots) for _ in group), group))]
    return other.text()


def world(seed, scale=1_000_003, steps=None):
    made = World(seed, scale)
    made.live(steps or made.r.choice((12, 40, 90, 160)))
    if made.often(.2):
        made.r.shuffle(made.book.rows)
    return made, made.rules()
