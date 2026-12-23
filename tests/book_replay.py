"""Work out the books a second time, after docs/events.md and apart from the program."""

from collections import Counter
from fractions import Fraction
from itertools import accumulate
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DIMS = ("place", "item", "lot", "purpose", "actor", "party")
PLACE, ITEM, LOT, PARTY = 2, 3, 4, 7
FOUND, MISSING = "equity:unidentified:found", "equity:unidentified:missing"
ORDER = ["open", "buy gain collect", "begin amend", "move use spend work achieve post", "yield", "sell earn pay apply lose", "close", "impair", "gap", "count void"]
RANKS = {kind: rank for rank, kinds in enumerate(ORDER) for kind in kinds.split()}
LOOKS = RANKS["impair"]
LOTS = {
    "job": ("held:reserved", "out:spent", "asset:wip", "made"), "build": ("held:reserved", "out:spent", "asset:plant:building", "made"),
    "run": ("held:transit", "out:used", "asset:wip", "mined"), "parcel": ("held:away", "out:used", "asset:wip", "landed"),
    "bid": (None,) * 4, "ask": ("held:reserved", None, None, None), "reserve": ("held:reserved", None, None, None),
    "contract": (None,) * 4, "claim": (None,) * 4, "custody": ("held:custody", None, None, None), "unresolved": ("held:reserved", None, None, None),
    "plant": ("held:service", "out:spent", "asset:plant", "salvaged"), "right": (None, None, "asset:right", None), "prepaid": (None, None, "asset:advance", None),
}
ASSETS = ("plant", "right", "prepaid")
MONEY = {
    "cash": "asset:cash", "escrow": "asset:restricted", "receivable": "asset:receivable", "advance": "asset:advance", "lent": "asset:lent",
    "right": "asset:right", "payable": "liability:payable", "deposit": "liability:deposit", "unearned": "liability:unearned", "tax": "liability:tax",
    "borrowed": "liability:borrowed", "interest": "liability:interest", "declared": "liability:declared", "provision": "liability:provision",
    "contributed": "equity:contributed", "distributed": "equity:distributed", "support": "revenue:support", "grant": "revenue:grant",
    "recovery": "revenue:recovery", "gain": "revenue:gain",
}
COST = {word: f"expense:{word}" for word in "goods fuel supplies upkeep labor fee freight premium waste loss shrinkage credit interest tax penalty aid other".split()}
COST |= {"disposal": "expense:impairment:disposal", "distributed": "equity:distributed"}
INCOME = {"interest": "revenue:interest", "support": "revenue:support", "grant": "revenue:grant", "unearned": "liability:unearned", "deposit": "liability:deposit"}
CLAIMS = {account for account in MONEY.values() if account.startswith("liability:")} | {"asset:receivable", "asset:advance", "asset:lent"}
TERMS = ("committed", "promised", "claimed", "exposed")


def chart():
    letters = dict(zip("pilqaw", DIMS))
    rows = re.findall(r'^    (row|once)\("([a-z:]+)", .*?(?:"([pilqaw]*)")?\),$', (ROOT / "crates/ledger/src/chart.rt").read_text(), re.M)
    return {code: DIMS if how == "once" else tuple(letters[letter] for letter in takes) for how, code, takes in rows}


TAKES = chart()


class Refused(Exception):
    pass


class Short(Refused):
    pass


def need(fact, why):
    if not fact:
        raise Refused(why)


def code(account):
    return ":".join(account.split(":")[:2])


def account(words, word, other=None):
    head, _, tail = word.partition(":")
    if head not in words:
        need(other, f"unknown word {word}")
        return f"{other}:{word}"
    return words[head] + (f":{tail}" if tail else "")


def number(row, key):
    return None if row.get(key) is None else int(row[key])


def nearest(cost, units, every):
    return (Fraction(cost * units, every) + Fraction(1, 2)).__floor__() if every else 0


def split(total, weights):
    need(sum(weights), "the weights add up to zero")
    ends = [0] + [nearest(total, seen, sum(weights)) for seen in accumulate(weights)]
    return [after - before for before, after in zip(ends, ends[1:])]


def share(takers, total):
    told, silent = sum(amount or 0 for amount, _ in takers), [weight for amount, weight in takers if amount is None]
    if total is None:
        need(not silent, "nobody says how much")
        total = told
    need(told == total or told < total and silent, "the sides differ")
    if not silent or told == total:
        return [amount or 0 for amount, _ in takers]
    need(len(silent) == 1 or None not in silent, "nobody says how to share")
    parts = iter(split(total - told, silent if len(silent) > 1 else [1]))
    return [next(parts) if amount is None else amount for amount, _ in takers]


def lines(rows):
    return [(number(row, "amount"), number(row, "weight")) for row in rows]


def takers(goods, rows, mixed):
    silent = [row for row in goods if row.get("amount") is None]
    told = any("weight" in row for row in silent + rows)
    alike = not told and (mixed or len({row.get("item") for row in silent}) == 1)
    return [(number(row, "amount"), number(row, "weight") if "weight" in row or row["whole"] or not alike else int(row["units"])) for row in goods] + lines(rows)


def total(rows):
    amounts = [number(row, "amount") for row in rows]
    return None if not rows or None in amounts else sum(amounts)


class Books:
    def __init__(self, inside):
        self.inside, self.sums, self.lots, self.steps = inside, Counter(), {}, []

    def act(self, event, strict):
        sums, lots = self.sums.copy(), dict(self.lots)
        self.at, self.data = {dim: event["at"].get(dim) for dim in DIMS}, event["data"]
        self.now, self.strict, self.steps = int(event["effectiveMs"]), strict, []
        self.basis = self.data.get("basis", "observed" if event["evidence"] else "asserted")
        try:
            {"yield": self.finish, "pay": self.settle, "collect": self.settle, "apply": self.settle, "earn": self.sell,
             "work": self.record, "achieve": self.record, "post": self.record}.get(event["kind"], getattr(self, event["kind"], None))()
            self.settled()
            need(all(abs(self.sums[cell]) < 2 ** 63 for step in self.steps for cell in step[1:3]), "more than the books can keep")
        except Refused:
            self.sums, self.lots = sums, lots
            raise
        return self.steps

    def rows(self, name):
        return [{**row, "whole": name == "plant" or name == "give" and "units" not in row} for row in self.data.get(name, [])]

    def goods(self):
        return self.rows("goods") + self.rows("plant")

    def fill(self, row):
        return {dim: row.get(dim) or self.at[dim] for dim in DIMS}

    def cell(self, unit, name, at):
        return (unit, name, *(at.get(dim) if dim in TAKES[code(name)] else None for dim in DIMS))

    def money(self, name, at):
        return self.cell("cr", name, at)

    def has(self, cell):
        return max(self.sums[cell], 0)

    def step(self, amount, source, target, basis=None):
        if amount and source != target:
            self.sums[source] -= amount
            self.sums[target] += amount
            self.steps.append((amount, source, target, basis or self.basis))

    def note(self, cell, now):
        contra, has = self.cell(cell[0], "memo:contra", {"lot": cell[LOT]}), self.has(cell)
        self.step(max(now - has, 0), contra, cell)
        self.step(max(has - now, 0), cell, contra)

    def of(self, lot, start):
        cells = [cell for cell, amount in self.sums.items() if amount and cell[LOT] == lot and cell[1].startswith(start)]
        return sorted(cells, key=lambda cell: (cell[1], cell[0], *(dim or "" for dim in cell[2:])))

    def lot(self, name):
        lot = self.lots.get(name)
        need(lot, f"{name} has not begun")
        if lot["missing"]:
            self.lots[name] = lot = {**lot, "open": True, "missing": False}
            for cell in self.of(name, "out:missing"):
                self.step(self.has(cell), cell, self.cell(cell[0], "held:service", dict(zip(DIMS, cell[2:]))), "unexplained")
            for cell in self.of(name, MISSING):
                self.step(self.has(cell), cell, self.money("asset:plant", dict(zip(DIMS, cell[2:]))), "unexplained")
        need(lot["open"], f"{name} has ended")
        return lot

    def kind(self, name):
        return self.lots.get(name, {}).get("as")

    def change(self, name, **news):
        self.lots[name] = {**self.lots[name], **news}

    def held(self, row, side=None):
        if row.get("place") or row.get("lot"):
            return row.get("place") or self.at["place"], row.get("lot")
        return (side.get("place"), side.get("lot")) if side else (self.at["place"], None)

    def there(self, row, item, side=None):
        name = self.at["lot"]
        inside = name and any(cell[0] == f"item:{item}" for cell in self.of(name, "held:"))
        need(side or row.get("place") or row.get("lot") or not inside, f"nobody says whether it is in {name}")
        return self.held(row, side)

    def pool(self, hold, item, hull=False):
        place, name = hold
        need(place or name, "nobody says where")
        state, cost = "held:free", "asset:stock"
        if name:
            lot = self.lot(name)
            state, cost = LOTS[lot["as"]][0], "asset:plant" if lot["as"] == "plant" else cost
            need(state and lot["as"] != "custody", f"{name} holds no goods of ours")
            need(hull or lot["as"] != "plant" or lot["at"]["item"] != item, f"{name} is the ship itself")
            place = place if lot["as"] == "unresolved" else lot["at"]["place"]
        at = {"place": place, "item": item, "lot": name}
        return self.cell(f"item:{item}", state, at), self.cell(f"unpriced:{item}", state, at), self.money(cost, at)

    def inside_of(self, name):
        return [self.pool((cell[PLACE], name), cell[0].removeprefix("item:"), True) for cell in self.of(name, "held:") if cell[0].startswith("item:")]

    def take(self, pool, units):
        if self.has(pool[0]) < units:
            if self.strict:
                raise Short(f"not enough {pool[0]}")
            self.find(pool, units - self.has(pool[0]))
        every = self.has(pool[0])
        return units, nearest(self.has(pool[1]), units, every), nearest(self.has(pool[2]), units, every)

    def out(self, pool, load, name, at, basis=None):
        self.step(load[0], pool[0], self.cell(pool[0][0], name, at), basis)
        self.step(load[1], pool[1], self.cell(pool[1][0], name, at), basis)

    def leave(self, pool, load, cost, name, at):
        self.step(load[2], pool[2], cost, "allocated")
        self.out(pool, load, name, at)

    def arrive(self, pool, name, at, units, blank, basis=None):
        self.step(units, self.cell(pool[0][0], name, at), pool[0], basis)
        self.step(blank, self.cell(pool[1][0], name, at), pool[1], basis)

    def carry(self, source, target, units):
        need(source[0] != target[0], "the same holding twice")
        load = self.take(source, units)
        self.step(load[2], source[2], target[2], "allocated")
        self.step(load[0], source[0], target[0])
        self.step(load[1], source[1], target[1])

    def find(self, pool, units):
        item = pool[0][0].removeprefix("item:")
        shelves = [self.pool((cell[PLACE], None), item) for cell in list(self.sums) if cell[:2] == (pool[0][0], "held:free")]
        price = 0
        for pools in ([pool], shelves):
            known = sum(self.has(one[0]) - self.has(one[1]) for one in pools)
            if known:
                price = nearest(sum(self.has(one[2]) for one in pools), units, known)
                break
        at = dict(zip(DIMS, pool[2][2:]))
        self.step(price, self.money(FOUND, at), pool[2], "unexplained")
        self.arrive(pool, "in:found", at, units, 0 if known else units, "unexplained")

    def vanish(self, pool, units):
        load, at = self.take(pool, units), dict(zip(DIMS, pool[2][2:]))
        self.step(load[2], pool[2], self.money(MISSING, at), "unexplained")
        self.out(pool, load, "out:missing", at, "unexplained")

    def purse(self, row):
        name, at = account(MONEY, row["as"]), self.fill(row)
        if name == "asset:restricted":
            return self.escrow(at["lot"])
        need(name != "asset:cash" or at["place"], "cash needs a place")
        return self.money(name, self.known(at))

    def known(self, at):
        lot = self.lots.get(at["lot"])
        return {**at, "party": at["party"] or (lot["at"]["party"] if lot else None)}

    def escrow(self, name):
        need(name, "money set aside belongs to a lot")
        lot = self.lot(name)
        need(lot["as"] not in ASSETS, f"{name} holds no money")
        return next(iter(self.of(name, "asset:restricted")), self.money("asset:restricted", {**lot["at"], "lot": name}))

    def till(self, row, side=None):
        place, name = self.held(row, side)
        if name:
            return self.escrow(name)
        need(place, "cash needs a place")
        return self.money("asset:cash", {"place": place})

    def ends(self, rows, every):
        out = []
        for row, amount in zip(rows, share(lines(rows), every)):
            cell = self.purse(row)
            agreed = "agreed" if self.basis == "observed" and code(cell[1]) in CLAIMS else self.basis
            out.append((cell, amount, "allocated" if "weight" in row else agreed))
        return out

    def pair(self, source, target):
        need(sum(end[1] for end in source) == sum(end[1] for end in target), "the sides differ")
        self.match([list(end) for end in source if end[1]], [list(end) for end in target if end[1]])

    def match(self, source, target):
        rank = ["observed", "agreed", "allocated", "estimated", "asserted", "unexplained"].index
        while source and target:
            (one, left, first), (other, right, second) = source[0], target[0]
            basis = max(first, second, key=rank)
            paid = any(code(cell[1]) in ("asset:cash", "asset:restricted") for cell in (one, other))
            self.step(min(left, right), one, other, self.basis if paid and basis == "agreed" else basis)
            source[0][1] -= min(left, right)
            target[0][1] -= min(left, right)
            source, target = [end for end in source if end[1]], [end for end in target if end[1]]
        return source, target

    def dues(self, rows):
        for row in rows:
            if "dueMs" in row:
                need(code(account(MONEY, row["as"])) in CLAIMS, "only a claim or a debt falls due")
                self.falls(self.known(self.fill(row)), int(row["dueMs"]))

    def falls(self, at, time):
        self.note(self.cell("clock", "memo:due", at), time)

    def lower(self, name, amount):
        lot = self.lots.get(self.at["lot"])
        if lot:
            cell = self.money(name, {**lot["at"], "lot": self.at["lot"]})
            self.note(cell, max(self.has(cell) - amount, 0))

    def settled(self):
        touched = {(cell[LOT], cell[PARTY]) for step in self.steps for cell in step[1:3] if code(cell[1]) in CLAIMS and cell[LOT]}
        for name, party in sorted(touched, key=str):
            left = [cell for cell in self.of(name, "") if cell[PARTY] == party]
            if not self.lots.get(name, {}).get("open") and not any(code(cell[1]) in CLAIMS for cell in left):
                for cell in left:
                    if cell[1] == "memo:due":
                        self.note(cell, 0)

    def pot(self, name, word=None):
        lot = self.lot(name)
        base = LOTS[lot["as"]][2]
        need(base, f"{name} collects no cost")
        return self.money(f"{base}:{word}" if word and lot["as"] not in ASSETS else base, {**lot["at"], "lot": name})

    def pots(self, name):
        base = LOTS[self.kind(name)][2]
        return [cell for cell in self.of(name, code(base))] if base else []

    def aims(self):
        if "into" in self.data:
            return self.data["into"]
        need(self.at["lot"] in self.lots and LOTS[self.kind(self.at["lot"])][2], "nobody says what for")
        return [{"to": self.at["lot"]}]

    def aim(self, row, item=None):
        at = self.fill(row)
        if row.get("to"):
            return self.pot(row["to"], row.get("as")), LOTS[self.kind(row["to"])][1], {**at, "lot": row["to"]}
        need(row["as"] != "kind", "only the cost of a lot has kinds")
        if row["as"] == "stock":
            pool = self.pool((at["place"], row.get("lot")), row["item"])
            need(self.has(pool[0]), "no goods to carry the cost")
            return pool[2], "out:spent", at
        name = account(COST, row["as"])
        way = {"expense:aid": "out:given", "expense:labor": "out:given", "equity:distributed": "out:given:distributed"} | dict.fromkeys(("expense:waste", "expense:loss", "expense:shrinkage"), "out:lost")
        at["item"] = row.get("item") or item or at["item"]
        return self.money(name, at), way.get(code(name), "out:used"), at

    def deal(self, pots, amount, target):
        if amount:
            for pot, part in zip(pots, split(amount, [self.has(pot) for pot in pots])):
                self.step(part, pot, target(pot), "allocated") if part else None

    def sink(self, row, pots, amount):
        if row.get("as") == "kind" and not row.get("to"):
            return self.deal(pots, amount, lambda pot: self.money(account(COST, self.word(pot)), self.fill(row)))
        cell = self.aim(row)[0]
        if row.get("to"):
            self.change(row["to"], doubt=max(self.lots[name]["doubt"] for name in (row["to"], self.at["lot"])))
        return self.deal(pots, amount, lambda _: cell)

    def word(self, pot):
        word = re.sub(r"^asset:(wip|plant:building|[a-z]+):?", "", pot[1])
        need(word, "this cost has no name")
        return word

    def lift(self, row, side=None):
        if row["whole"]:
            return self.strip(self.fill(row)["lot"])
        pool = self.pool(self.there(row, row["item"], side), row["item"])
        return [(pool, self.take(pool, int(row["units"])))]

    def come(self, row, side=None):
        return self.install(row, side) if row["whole"] else self.pool(self.held(row, side), row["item"])

    def install(self, row, side):
        name = self.fill(row)["lot"]
        need(not self.lots.get(name, {}).get("open"), f"{name} is here already")
        need(row.get("item"), f"nobody says what {name} is")
        place = row.get("place") or (side or {}).get("place") or self.at["place"]
        self.lots[name] = self.fresh("plant", {"place": place, "item": row["item"]})
        return self.pool((place, name), row["item"], True)

    def fresh(self, kind, at, **more):
        return {"as": kind, "open": True, "missing": False, "at": {dim: at.get(dim) for dim in DIMS if dim != "lot"}, "doubt": Fraction(0), "since": self.now, "due": None, "with": None,
                "recipe": None, **more}

    def ship(self, name):
        lot = self.lot(name)
        need(lot["as"] == "plant", f"{name} is no ship")
        return lot

    def strip(self, name):
        self.ship(name)
        out = [(pool, self.take(pool, self.has(pool[0]))) for pool in self.inside_of(name)]
        self.change(name, open=False)
        return out

    def berth(self, name, place):
        lot = self.ship(name)
        pools = self.inside_of(name)
        if lot["at"]["place"] != place:
            self.change(name, at={**lot["at"], "place": place})
            for pool in pools:
                self.carry(pool, self.pool((place, name), pool[0][0].removeprefix("item:"), True), self.has(pool[0]))

    def absent(self, name):
        self.ship(name)
        for pool in self.inside_of(name):
            self.vanish(pool, self.has(pool[0]))
        self.change(name, open=False, missing=True)

    def entrust(self, item, units, name, comes):
        at = {**self.lot(name)["at"], "lot": name}
        owner, here = self.cell(f"item:{item}", "custody:owner", at), self.cell(f"item:{item}", "held:custody", at)
        need(comes or self.has(here) >= units, "not so much is here")
        self.step(units, *((owner, here) if comes else (here, owner)))

    def open(self):
        start = self.money("equity:opening", {})
        for cell, amount, basis in self.ends(self.data.get("balances", []), None):
            self.step(amount, *((start, cell) if cell[1].startswith("asset:") else (cell, start)), basis)
        self.dues(self.data.get("balances", []))
        for row in self.goods():
            pool, units = self.come(row), int(row.get("units", 1))
            self.step(number(row, "amount") or 0, start, pool[2])
            self.arrive(pool, "in:opening", self.fill(row), units, units if row.get("amount") is None else 0)
        rows = self.data.get("into", [])
        for row, amount in zip(rows, share(lines(rows), None)):
            self.step(amount, start, self.aim(row)[0])

    def gain(self):
        way = {"contributed": "given"}.get(self.data["how"], self.data["how"])
        for row in self.goods():
            pool, units, at = self.come(row, self.data.get("to")), int(row.get("units", 1)), self.fill(row)
            self.step(number(row, "amount") or 0, self.money("equity:contributed", at), pool[2])
            self.arrive(pool, f"in:{way}", at, units, units if "amount" in row and row["amount"] is None else 0)

    def buy(self):
        need(self.at["party"] not in self.inside, "one of us")
        charges = sum(share(lines(self.data.get("charges", [])), None))
        source, doubt, by, back = [], Fraction(0), self.data.get("by", []), self.data.get("back", [])
        for row in self.rows("give"):
            for pool, load in self.lift(row):
                need(pool[2] not in [end[0] for end in source], "given twice")
                source.append((pool[2], load[2], "allocated"))
                doubt = max(doubt, Fraction(load[1], load[0]))
                self.out(pool, load, "out:sold", self.fill(row))
        given = sum(end[1] for end in source)
        paid = number(self.data, "total") or total(by) or (0 if source and not by else None)
        bill = None if paid is None else given + paid - (total(back) or 0) - charges
        need(bill is None or bill >= 0, "more comes back than was given")
        rows = self.goods()
        need(rows, "nothing bought")
        prices = share(takers(rows, [], False), bill)
        extras = split(charges, prices) if sum(prices) and charges else share(takers([{**row, "amount": None} for row in rows], [], True), charges) if charges else [0] * len(rows)
        target, pools = [], []
        for row, price, extra in zip(rows, prices, extras):
            pools.append(self.come(row, self.data.get("to")))
            target += [(pools[-1][2], price, self.basis), (pools[-1][2], extra, "allocated" if len(rows) > 1 else self.basis)]
        target += self.ends(back, None)
        paid = sum(end[1] for end in target) - given
        source += self.ends(by, paid) if by else []
        self.pair(source, target)
        for row, pool in zip(rows, pools):
            units = int(row.get("units", 1))
            self.arrive(pool, "in:bought", self.fill(row), units, -(-units * doubt.numerator // doubt.denominator))
        self.lower("memo:committed", paid)
        self.dues(by + back)

    def sell(self):
        need(self.at["party"] not in self.inside, "one of us")
        rows, services, by = self.goods(), self.data.get("services", []), self.data["by"]
        need(rows or services, "nothing sold")
        parts = takers(rows, services, False)
        prices = share(parts, number(self.data, "total") or total(by))
        target = self.ends(by, sum(prices))
        purse = target[0][0]
        basis = ["allocated" if amount is None and len(parts) > 1 else self.basis for amount, _ in parts]
        target = [list(end) for end in target if end[1]]
        for row, price, told in zip(rows, prices, basis):
            source = [(self.money("revenue:goods", self.fill(row)), price, told)]
            if row["whole"]:
                source, target = self.dispose(row, price, told), target
            _, target = self.match([list(end) for end in source if end[1]], target)
        for row, price, told in zip(services, prices[len(rows):], basis[len(rows):]):
            _, target = self.match([[self.money(account(INCOME, row["as"], "revenue:service"), self.fill(row)), price, told]], target)
        charges = self.data.get("charges", [])
        for row, amount in zip(charges, share(lines(charges), None)):
            self.step(amount, purse, self.aim(row)[0])
        for row in rows:
            if not row["whole"]:
                for pool, load in self.lift(row, self.data.get("from")):
                    self.leave(pool, load, self.money("expense:goods", self.fill(row)), "out:sold", self.fill(row))
        self.lower("memo:promised", sum(prices))
        self.dues(by)

    def dispose(self, row, price, basis):
        at, source = self.fill(row), []
        at["item"] = self.lots.get(at["lot"], {"at": {"item": None}})["at"]["item"]
        for pool, load in self.lift(row):
            source.append([pool[2], load[2], "allocated"])
            self.out(pool, load, "out:sold", at)
        cost = sum(end[1] for end in source)
        if price < cost:
            source, _ = self.match([end for end in source if end[1]], [[self.money("expense:impairment:disposal", at), cost - price, basis]])
        return source + [[self.money("revenue:gain", at), max(price - cost, 0), basis]]

    def move(self):
        side, to = self.data.get("from"), self.data.get("to")
        goal = (to.get("place"), to.get("lot")) if to else (self.at["place"], None)
        for row in self.goods():
            if row["whole"]:
                place = to.get("place") if to else self.at["place"]
                need(place, "nobody says where to")
                self.berth(self.fill(row)["lot"], place)
            else:
                self.haul(row["item"], int(row["units"]), self.there(row, row["item"], side), goal)
        for row in self.rows("cash"):
            source, target = self.till(row, side), self.till({}, to)
            need(source != target, "the same holding twice")
            self.step(int(row["amount"]), source, target)

    def haul(self, item, units, source, target):
        guests = [self.kind(name) == "custody" for _, name in (source, target)]
        ours = [None if guest else self.pool(hold, item) for guest, hold in zip(guests, (source, target))]
        if not any(guests):
            return self.carry(*ours, units)
        for guest, hold, comes in zip(guests, (source, target), (False, True)):
            if guest:
                self.entrust(item, units, hold[1], comes)

    def begin(self):
        name, kind, side = self.at["lot"], self.data["as"], self.data.get("from")
        need(not self.lots.get(name, {}).get("open"), f"{name} has begun already")
        need(kind != "plant" or [row["units"] for row in self.data["goods"]] == ["1"], "an asset is one unit")
        at = {**self.at, "item": self.data["goods"][0]["item"] if kind == "plant" else None}
        self.lots[name] = self.fresh(kind, at, due=number(self.data, "dueMs"), recipe=self.data.get("recipe"), **{"with": self.data.get("with")})
        if kind not in ASSETS:
            self.note(self.cell("count", f"memo:open:{kind}", {**at, "lot": name}), 1)
        if self.data.get("with"):
            self.ship(self.data["with"])
            self.busy(self.lots[name], 1)
        self.amend()
        for row in self.rows("goods"):
            place = self.held(row, side)[0]
            if kind == "custody":
                self.entrust(row["item"], int(row["units"]), name, True)
            else:
                self.carry(self.pool(self.held(row, side), row["item"]), self.pool((place, name), row["item"], True), int(row["units"]))
        for row in self.rows("cash"):
            source = self.till(row, side)
            place = {"place": source[PLACE]} if kind == "unresolved" else {}
            target = self.pot(name) if kind in ASSETS else self.money("asset:restricted", {**at, **place, "lot": name})
            self.pair([(source, int(row["amount"]), self.basis)], [(target, int(row["amount"]), self.basis)])

    def busy(self, lot, more):
        cell = self.cell("count", "memo:open:busy", {**lot["at"], "lot": lot["with"]})
        self.note(cell, self.has(cell) + more)

    def product(self, lot, name, item):
        recipe = f":{lot['recipe']}" if lot["recipe"] else ""
        return self.cell(f"item:{item}", f"memo:open:product{recipe}", {**lot["at"], "lot": name})

    def amend(self):
        name, due = self.at["lot"], number(self.data, "dueMs")
        if name not in self.lots and not any(key in self.data for key in ("makes", *TERMS)):
            owed = {cell[PARTY] for cell in self.of(name, "") if code(cell[1]) in CLAIMS}
            need(len(owed) == 1 if not self.at["party"] else self.at["party"] in owed, f"{name} is no open claim or debt of one party")
            return self.falls({**self.at, "party": self.at["party"] or min(owed, key=str)}, due) if due is not None else None
        lot = self.lot(name)
        for term in TERMS:
            if term in self.data:
                self.note(self.money(f"memo:{term}", {**lot["at"], "lot": name}), int(self.data[term]))
        if "makes" in self.data:
            need(lot["as"] in ("job", "build"), "only a job makes something")
            for cell in self.of(name, "memo:open:product"):
                self.note(cell, 0)
            for row in self.data["makes"]:
                cell = self.product(lot, name, row["item"])
                self.note(cell, self.has(cell) + int(row["units"]))
        if due is not None:
            self.change(name, due=due)
            self.falls({**lot["at"], "lot": name}, due)

    def use(self):
        rows = self.aims()
        weights = [1] if len(rows) == 1 else [number(row, "weight") or 0 for row in rows]
        for good in self.rows("goods"):
            for row, units in zip(rows, split(int(good["units"]), weights)):
                cost, way, at = self.aim(row, good["item"])
                need(way, "this lot takes no goods")
                for pool, load in self.lift({**good, "units": units}, self.data.get("from")):
                    self.leave(pool, load, cost, way, at)
                    if row.get("to"):
                        self.taint(row["to"], load)

    def taint(self, name, load):
        if load[0]:
            self.change(name, doubt=max(self.lots[name]["doubt"], Fraction(load[1], load[0])))

    def spend(self):
        rows, by, back = self.aims(), self.data["by"], self.data.get("back", [])
        repaid = total(back) or 0
        every = total(by) or (total(rows) + repaid if total(rows) else self.lapse(by))
        need(repaid < every, "more comes back than was paid")
        source, target = self.ends(by, every), []
        for row, amount in zip(rows, share(lines(rows), every - repaid)):
            shared = len(rows) > 1 and "amount" not in row
            target.append((self.aim(row)[0], amount, "allocated" if shared else self.basis))
        self.pair(source, target + self.ends(back, None))
        self.lower("memo:committed", every)
        self.dues(by + back)

    def lapse(self, by):
        name = self.fill(by[0])["lot"]
        lot = self.lots.get(name)
        need(len(by) == 1 and lot and by[0]["as"] == {"right": "right", "prepaid": "advance"}.get(lot["as"]) and lot["due"] is not None, "nobody says how much")
        now, cell = max(min(self.now, lot["due"]), lot["since"]), self.purse(by[0])
        amount = nearest(self.has(cell), now - lot["since"], lot["due"] - lot["since"]) if lot["due"] > lot["since"] else self.has(cell)
        self.change(name, since=now)
        need(amount, "no time has passed")
        return amount

    def settle(self):
        source, target = self.data["from"], self.data["to"]
        every = total(source) or total(target)
        need(every, "nobody says how much")
        source, target = self.ends(source, every), self.ends(target, every)
        need(not {end[0] for end in source} & {end[0] for end in target}, "one line on both sides")
        self.pair(source, target)
        self.lower("memo:claimed", sum(amount for cell, amount, _ in source if code(cell[1]) == "revenue:recovery"))
        self.dues(self.data["from"] + self.data["to"])

    def finish(self):
        name, to = self.at["lot"], self.data.get("to")
        lot = self.lot(name)
        way = LOTS[lot["as"]][3]
        need(way, f"{name} makes nothing")
        need(bool(self.data.get("final")) != bool(number(self.data, "left")), "nobody says whether more comes")
        need(self.data.get("final") or lot["as"] != "plant", "one asset")
        cost = self.pot(name)
        for row in self.rows("used"):
            for pool, load in self.lift(row, {"place": self.at["place"], "lot": name}):
                self.leave(pool, load, cost, LOTS[lot["as"]][1], {**self.fill(row), "lot": name})
                self.taint(name, load)
        pots = self.pots(name)
        if lot["as"] == "plant":
            pots = []
            for pool in self.inside_of(name):
                load = self.take(pool, self.has(pool[0]))
                self.out(pool, load, "out:spent", self.at)
                self.taint(name, load)
                pots.append(pool[2])
        rows, into = self.goods(), self.data.get("into", [])
        parts, every = takers(rows, into, True), sum(self.has(pot) for pot in pots)
        now = every if "left" not in self.data else split(every, [sum(weight or 0 for _, weight in parts), int(self.data["left"])])[0]
        need(parts or not now, "nobody says where the cost goes")
        prices, doubt = share(parts, now), self.lots[name]["doubt"]
        for row, price in zip(rows, prices):
            how, units = row.get("how") or self.data.get("how") or way, int(row.get("units", 1))
            need(to or row.get("place") or row.get("lot") or lot["as"] in ("job", "build"), "nobody says where it lands")
            pool = self.install(row, to) if row["whole"] else self.pool(self.held(row, to), row["item"])
            if how == "landed":
                need(not row["whole"], "an asset does not land")
                self.carry(self.pool((self.at["place"], name), row["item"]), pool, units)
            self.deal(pots, price, lambda _, cell=pool[2]: cell)
            if how != "landed":
                self.arrive(pool, f"in:{how}", {**self.fill(row), "lot": name}, units, -(-units * doubt.numerator // doubt.denominator))
            if lot["as"] in ("job", "build"):
                cell = self.product(lot, name, row.get("item"))
                self.note(cell, max(self.has(cell) - units, 0))
        for row, price in zip(into, prices[len(rows):]):
            self.sink(row, pots, price)
        if self.data.get("final"):
            self.end(name)

    def close(self):
        name, to = self.at["lot"], self.data.get("to")
        lot = self.lot(name)
        if lot["as"] == "plant":
            return self.dismiss(name, to)
        if lot["as"] == "custody":
            for cell in self.of(name, "held:custody"):
                self.entrust(cell[0].removeprefix("item:"), self.has(cell), name, False)
        for pool in self.inside_of(name) if lot["as"] != "custody" else []:
            need(to or lot["as"] == "unresolved", "nobody says where the goods go")
            goal = (pool[0][PLACE], None) if lot["as"] == "unresolved" else (to.get("place"), to.get("lot"))
            self.carry(pool, self.pool(goal, pool[0][0].removeprefix("item:")), self.has(pool[0]))
        for cell in self.of(name, "asset:restricted"):
            row = next(iter(self.rows("cash")), None)
            need(row or lot["as"] == "unresolved", "nobody says where the credits go")
            till = self.money("asset:cash", {"place": cell[PLACE]}) if lot["as"] == "unresolved" else self.till(row)
            need(lot["as"] == "unresolved" or number(row, "amount") in (None, self.has(cell)), "it holds another amount")
            self.step(self.has(cell), cell, till)
        pots, rows = self.pots(name), self.data.get("into", [])
        need(rows or not pots, "nobody says where the cost goes")
        for row, part in zip(rows, share(lines(rows), sum(self.has(pot) for pot in pots))):
            self.sink(row, pots, part)
        return self.end(name)

    def end(self, name):
        lot = self.lot(name)
        need(not self.inside_of(name) and not self.of(name, "asset:"), f"{name} still holds something")
        for cell in self.of(name, "memo:"):
            if code(cell[1]) not in ("memo:counted", "memo:unknown", "memo:contra") and cell[1] != "memo:open:busy":
                self.note(cell, 0)
        if lot["with"]:
            self.busy(lot, -1)
        self.change(name, open=False)

    def dismiss(self, name, to):
        rows, pools = self.data.get("into", []), self.inside_of(name)
        need(rows or to, "nobody says where it goes")
        if not rows:
            for pool in pools:
                self.carry(pool, self.pool((to.get("place"), to.get("lot")), pool[0][0].removeprefix("item:")), self.has(pool[0]))
            return self.end(name)
        _, way, at = self.aim(rows[0])
        need(way, "this lot takes no goods")
        loads = [self.take(pool, self.has(pool[0])) for pool in pools]
        for pool, load in zip(pools, loads):
            self.out(pool, load, way, at)
            self.taint(name, load)
        for row, amount in zip(rows, share(lines(rows), sum(load[2] for load in loads))):
            self.sink(row, [pool[2] for pool in pools], amount)
        return self.end(name)

    def lose(self):
        side, name = self.data.get("from"), f"expense:loss:{self.data['cause']}"
        for row in self.goods():
            lot = None if row["whole"] else self.there(row, row["item"], side)[1]
            if self.kind(lot) == "custody":
                self.entrust(row["item"], int(row["units"]), lot, False)
                continue
            own = self.fill(row)
            own["item"] = self.lot(own["lot"])["at"]["item"] if row["whole"] else row["item"]
            for pool, load in self.lift(row, side):
                at = {**own, "place": own["place"] or pool[0][PLACE]}
                self.leave(pool, load, self.money(name, at), "out:lost", at)
        for row in self.rows("cash"):
            self.step(int(row["amount"]), self.till(row, side), self.money(name, self.fill(row)))

    def impair(self):
        name = "expense:impairment" + (f":{self.data['cause']}" if "cause" in self.data else "")
        moves = []
        for row in self.goods():
            own = self.fill(row)
            source = self.pot(own["lot"]) if row["whole"] else self.pool(self.there(row, row["item"]), row["item"])[2]
            moves.append((source, self.money(name, {**own, "item": source[ITEM]}), int(row["amount"])))
        for row in self.data.get("claims", []):
            at = self.known(self.fill(row))
            moves.append((self.money(account(MONEY, row["as"]), at), self.money("expense:credit", at), int(row["amount"])))
        for source, target, amount in moves:
            need(amount <= self.has(source), "it stands lower")
            self.step(amount, source, target)

    def gap(self):
        how = self.data["how"]
        for row in self.goods():
            if how == "given-up":
                self.forget(row, row["item"] if not row["whole"] else None, row["whole"])
                continue
            name = self.fill(row)["lot"]
            if row["whole"] and self.lots.get(name, {}).get("missing"):
                self.lot(name) if how == "found" else None
            elif row["whole"] and how == "missing":
                self.absent(name)
            else:
                pool, units = self.install(row, None) if row["whole"] else self.pool(self.there(row, row["item"]), row["item"]), int(row.get("units", 1))
                need(how == "found" or self.has(pool[0]) >= units, "not so much is there")
                self.find(pool, units) if how == "found" else self.vanish(pool, units)
        for row in self.rows("cash"):
            if how == "given-up":
                self.forget(row, None, False)
                continue
            cell, amount = self.till(row), int(row["amount"])
            need(how == "found" or self.has(cell) >= amount, "not so much is there")
            self.differ(cell, amount if how == "found" else -amount)

    def differ(self, cell, more):
        at = dict(zip(DIMS, cell[2:]))
        self.step(more, self.money(FOUND, at), cell, "unexplained") if more > 0 else self.step(-more, cell, self.money(MISSING, at), "unexplained")

    def forget(self, row, item, whole):
        own = self.fill(row)
        place, name = (None, own["lot"]) if whole else self.there(row, item)
        if name:
            cells = [cell for cell in self.of(name, "out:missing") + self.of(name, MISSING) if whole or cell[0] == "cr" and cell[ITEM] == item or cell[0].split(":", 1)[-1] == item]
        else:
            units = [("cr", MISSING), *([(f"item:{item}", "out:missing"), (f"unpriced:{item}", "out:missing")] if item else [])]
            cells = [self.cell(unit, gone, {"place": place, "item": item}) for unit, gone in units]
        for cell in cells:
            at = dict(zip(DIMS, cell[2:]))
            goal = "expense:shrinkage" if cell[0] == "cr" else "out:lost"
            self.step(self.has(cell), cell, self.cell(cell[0], goal, {**own, **{dim: at[dim] or own[dim] for dim in ("place", "item", "lot")}}))
        if whole and self.lots.get(name, {}).get("missing"):
            self.change(name, missing=False)

    def count(self):
        for row in self.rows("goods"):
            item, seen = row["item"], number(row, "units")
            place, name = self.there(row, item)
            lot = self.lots.get(name)
            if seen == 0 and lot and not lot["open"] and not lot["missing"]:
                continue
            if lot and lot["as"] == "plant" and lot["at"]["item"] == item:
                need(seen in (None, 0, 1), "one asset")
                if seen == 0 and lot["open"]:
                    self.absent(name)
                if seen == 1:
                    self.berth(name, place) if place else self.lot(name)
            elif lot and lot["as"] == "custody":
                has = sum(self.has(cell) for cell in self.of(name, "held:custody") if cell[0] == f"item:{item}")
                self.entrust(item, abs((has if seen is None else seen) - has), name, seen is not None and seen > has)
            else:
                pool = self.pool((place, name), item)
                if seen is not None:
                    if not name:
                        self.answered(place, item, seen)
                    more = seen - self.has(pool[0])
                    self.find(pool, more) if more > 0 else self.vanish(pool, -more)
            lot = self.lots.get(name)
            self.mark({"place": lot["at"]["place"] if lot and lot["as"] != "unresolved" else place, "item": item, "lot": name}, f"item:{item}", seen)
        for row in self.rows("cash"):
            (place, name), seen = self.held(row), number(row, "amount")
            lot = self.lots.get(name)
            if seen == 0 and lot and not lot["open"] and not lot["missing"]:
                continue
            cell = self.till(row)
            if seen is not None:
                if not name:
                    self.answered(place, None, seen)
                self.differ(cell, seen - self.has(cell))
            self.mark(dict(zip(DIMS, cell[2:])), "cr", seen)

    def mark(self, at, unit, seen):
        counted, unknown = self.cell("count", "memo:counted", at), self.cell("count", "memo:unknown", at)
        if seen is None:
            return self.note(unknown, self.has(unknown) + 1)
        self.note(unknown, 0)
        self.note(counted, self.has(counted) + 1)
        return self.note(self.cell(unit, "memo:counted", at), seen)

    def answered(self, place, item, seen):
        waiting = [(lot["since"], name) for name, lot in self.lots.items() if lot["as"] == "unresolved" and lot["open"] and any(cell[PLACE] == place for cell in self.of(name, "asset:") + self.of(name, "held:"))]
        for _, name in sorted(waiting):
            if item:
                shelf, aside = self.pool((place, None), item), self.pool((place, name), item)
                back = min(max(seen - self.has(shelf[0]), 0), self.has(aside[0]))
                self.carry(aside, shelf, back) if back else None
                self.vanish(aside, self.has(aside[0]))
            else:
                for aside in self.of(name, "asset:restricted"):
                    if aside[PLACE] == place:
                        till = self.money("asset:cash", {"place": place})
                        self.step(min(max(seen - self.has(till), 0), self.has(aside)), aside, till)
                        self.differ(aside, -self.has(aside))
            if not self.of(name, "asset:") and not self.of(name, "held:"):
                self.end(name)

    def record(self):
        rows = [("ms", "time:available", f"time:{row['as']}", row, row, row) for row in self.data.get("time", [])]
        rows += [(row["unit"], "operator:budget", "operator:spent", row, row, row) for row in self.data.get("spent", [])]
        rows += [(f"metric:{row['metric']}", "outcome:measured", "outcome:achieved", row, row, row) for row in self.data.get("results", [])]
        rows += [(row["unit"], row["from"]["account"], row["to"]["account"], row["from"], row["to"], row) for row in self.data.get("moves", [])]
        for unit, one, other, start, goal, row in rows:
            start, goal = self.fill(start), self.fill(goal)
            need(not other.startswith("time:") or not goal["lot"] or self.kind(goal["lot"]) == "plant", "no ship")
            source, target = self.cell(unit, one, start), self.cell(unit, other, goal)
            need(source != target, "the same cell twice")
            need(not one.startswith(("held:", "in:", "out:", "custody:")), "goods move with the other kinds")
            self.step(int(row["amount"]), source, target, row.get("basis") if "moves" in self.data else None)

    def void(self):
        pass


def forgets(event):
    return event["kind"] == "gap" and event["data"]["how"] == "given-up"


def rank(event, root):
    return forgets(event), RANKS[event["kind"]], bool(event["data"].get("final")), root


def roots(events):
    first = {}
    for event in sorted(events, key=lambda event: event["revision"]):
        first[event["id"]] = first[event["corrects"]] if event["corrects"] else event["id"]
    return first


def replay(events, inside, until=None):
    first, latest = roots(events), {}
    for event in sorted(events, key=lambda event: event["revision"]):
        if until is None or int(event["admittedMs"]) <= until:
            latest[first[event["id"]]] = event
    books, booked, held = Books(inside), {}, []
    for time in sorted({int(event["effectiveMs"]) for event in latest.values()}):
        chains = sorted((root for root, event in latest.items() if int(event["effectiveMs"]) == time), key=lambda root: rank(latest[root], root))
        done = []
        for looks in (False, True):
            waiting = [root for root in chains if (RANKS[latest[root]["kind"]] >= LOOKS) == looks]
            while waiting:
                root, why = attempt(books, latest, waiting, booked)
                if root is None:
                    held += [(time, *rank(latest[root], root), latest[root]["id"], str(why[root])) for root in waiting]
                    break
                waiting.remove(root)
                done.append(root)
            for root in reversed(done):
                even(books, booked[root])
    return books, booked, [row[5:] for row in sorted(held)]


def attempt(books, latest, waiting, booked):
    why = {}
    for strict in (True, False):
        for root in waiting:
            if strict or isinstance(why[root], Short):
                try:
                    booked[root] = books.act(latest[root], strict)
                    return root, why
                except Refused as reason:
                    why[root] = reason
    return None, why


def even(books, steps):
    for cell in [cell for step in steps for cell in step[1:3]]:
        amount = books.sums[cell] * (-1 if cell[1].startswith("asset:") else 1)
        if cell[1].startswith(("asset:", "liability:")) and amount > 0:
            books.steps = []
            books.differ(cell, amount if cell[1].startswith("asset:") else -amount)
            steps += books.steps


def change(before, now):
    net, out = Counter(), Counter()
    for steps, sign in ((before, -1), (now, 1)):
        for amount, source, target, basis in steps:
            net[source, target, basis] += sign * amount
    for (source, target, basis), amount in net.items():
        out[(source, target, basis) if amount > 0 else (target, source, basis)] += abs(amount)
    return +out


def journal(events, inside):
    first, chains, before, out = roots(events), {}, {}, []
    for known in sorted({int(event["admittedMs"]) for event in events}):
        now = replay(events, inside, known)[1]
        new = sorted((event for event in events if int(event["admittedMs"]) == known), key=lambda event: (int(event["effectiveMs"]), event["revision"], event["id"]))
        for event in new:
            chain = chains.setdefault(first[event["id"]], {"entry": None, "revision": 0, "kind": None, "at": {}})
            chain.update(event=event, fresh=True)
        late = [(int(event["effectiveMs"]), event["id"]) for event in new]
        for root in [*now, *(root for root in chains if root in before and root not in now)]:
            moves, chain = change(before.get(root, []), now.get(root, [])), chains[root]
            if not moves:
                continue
            event, fresh, last = chain["event"], chain["fresh"], chain["entry"]
            chain["revision"] += 1
            chain.update(entry=event["id"] if fresh else f"{event['id']}/r{chain['revision']}", kind=chain["kind"] or event["kind"], fresh=False)
            if now.get(root):
                chain["at"] = {dim: name for dim, name in event["at"].items() if name is not None}
            proof = event["evidence"] if fresh else [name for time, name in late if time <= int(event["effectiveMs"])][-8:]
            out.append({"id": chain["entry"], "kind": chain["kind"], "effectiveMs": event["effectiveMs"], "observedMs": event["observedMs"], "admittedMs": str(known),
                        "revision": chain["revision"], "corrects": last, "evidence": proof, "at": chain["at"], "root": root, "moves": moves})
        before = now
    return out
