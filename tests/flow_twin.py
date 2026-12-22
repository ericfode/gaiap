"""Work out a flow report a second time, slowly and plainly, from the rules written in docs/flows.md."""

import re
from collections import Counter, defaultdict
from copy import copy
from itertools import groupby
from pathlib import Path
from typing import NamedTuple

BOOK = Path(__file__).resolve().parents[1] / "crates" / "ledger" / "src" / "chart.rt"
ROW = re.compile(r'(row|contra|once)\("([^"]+)",(?: (\w+),)? "([^"]+)", \w+(?:, "(\w+)")?\)')
MARKS = {"place": "p", "item": "i", "lot": "l", "purpose": "q", "actor": "a", "party": "w"}
BASES = ("observed", "agreed", "allocated", "estimated", "asserted", "unexplained")
EFFORT = ("time:work", "time:travel", "time:wait")
REST = ("time:idle", "time:offline")
WON = ("in:made", "in:mined", "in:salvaged", "in:looted")
UNDERWAY = ("held:transit", "held:away")
IN_SERVICE = "held:service"
PRODUCERS = ("build", "make", "move")
OWED_US = ("asset:receivable", "asset:advance", "asset:lent")
AWAITED = OWED_US + ("asset:restricted", "held:transit", "held:away", "held:reserved", "held:job", "memo:committed", "memo:promised", "memo:claimed", "memo:exposed")
SHELLS = {"job": True, "run": True, "build": True, "parcel": True, "bid": False, "ask": False, "reserve": False, "contract": False, "claim": False}
WORKSHOPS = WON + ("held:transit", "held:job", "memo:open:job", "memo:open:run", "memo:open:build", "memo:open:parcel")

ENDS = {
    "sold": ("expense:goods", "out:sold"), "made-into": ("out:spent",), "given": ("expense:aid", "out:given"),
    "taxed": ("expense:tax", "expense:penalty"), "paid-out": ("expense:interest", "equity:distributed"), "wasted": ("expense:idle", "expense:waste"),
    "lost": ("expense:loss", "expense:impairment", "expense:credit", "out:lost"), "unexplained": ("expense:shrinkage", "out:missing", "equity:unidentified"),
    "idle": ("time:idle",), "offline": ("time:offline",), "imputed": ("operator:imputed",), "achieved": ("outcome:achieved",), "claimed": ("outcome:claimed",)}
END = {code: end for end, codes in ENDS.items() for code in codes}
NATURES = {
    "equity:opening": "opening", "in:opening": "opening", "equity:contributed": "contributed", "equity:unidentified": "unexplained", "in:found": "unexplained",
    "revenue:grant": "granted", "revenue:recovery": "recovered", "revenue:gain": "gained", "in:bought": "bought", "in:mined": "mined", "in:made": "made",
    "in:salvaged": "salvaged", "in:looted": "looted", "in:given": "received", "time:available": "available", "operator:budget": "budget", "outcome:measured": "measured"}
SPOTS = {"asset:stock": "stock", "asset:writedown": "stock", "asset:wip": "job", "asset:plant": "plant", "asset:wear": "plant", "asset:right": "right",
    "equity:distributed": "end", "time:available": "outside", "operator:budget": "outside", "outcome:measured": "outside"}
SIDES = {"Asset": "purse", "Liability": "purse", "Equity": "outside", "Revenue": "outside", "In": "outside", "Expense": "end", "Out": "end", "Time": "end",
    "Operator": "end", "Outcome": "end", "Held": "goods", "Custody": "beside", "Register": "beside"}
MONEY = ("Asset", "Liability", "Equity", "Revenue", "Expense")


class Class(NamedTuple):
    element: str
    line: str
    takes: str


class Cell(NamedTuple):
    account: str
    unit: str
    place: str | None
    item: str | None
    lot: str | None
    purpose: str | None
    actor: str | None
    party: str | None


class Move(NamedTuple):
    amount: int
    source: Cell
    target: Cell
    basis: str
    clears: str | None


class Tank(NamedTuple):
    spot: str
    code: str
    tail: str
    unit: str
    place: str | None
    item: str | None
    lot: str | None
    purpose: str | None
    party: str | None


class Origin(NamedTuple):
    unit: str
    nature: str
    line: str
    word: str
    item: str | None
    place: str | None
    purpose: str | None
    party: str | None

    def key(self):
        return ",".join([self.unit, self.nature, self.line + (f":{self.word}" if self.word else ""), *(self[at] or "" for at in range(4, 8))])


class Way(NamedTuple):
    end: str
    line: str
    word: str | None
    item: str | None
    place: str | None
    lot: str | None
    purpose: str | None


class Mark(NamedTuple):
    carry: str
    nature: str
    unit: str
    purpose: str | None


def chart():
    rows = {}
    for kind, code, element, line, takes in ROW.findall(BOOK.read_text()):
        rows[code] = Class("Asset" if kind == "contra" else element, line, "pilqaw" if kind == "once" else takes)
    return rows


CHART = chart()


def code(cell):
    return ":".join(cell.account.split(":")[:2])


def tail(cell):
    return cell.account[len(code(cell)) + 1:]


def about(cell):
    return CHART[code(cell)]


def kind(cell):
    element, goods = about(cell).element, cell.unit.startswith("item:")
    if element in MONEY:
        return "money"
    if element in ("Held", "In", "Out"):
        return "goods" if goods else "paper"
    if element == "Custody":
        return "kept" if goods else "paper"
    return {"Time": "time", "Operator": "operator", "Outcome": "metric", "Register": "paper"}[element]


def spot(cell):
    if kind(cell) == "paper":
        return "beside"
    if cell.account.startswith("asset:plant:building"):
        return "job"
    if code(cell) == "equity:unidentified" and cell.item:
        return "end"
    return SPOTS.get(code(cell)) or SIDES[about(cell).element]


def unit(cell):
    return f"operator:{cell.unit}" if kind(cell) == "operator" and cell.unit in ("cr", "ms") else cell.unit


def item_of(text):
    return text.removeprefix("item:") if text.startswith("item:") else None


def end(account_code):
    return END.get(account_code, "used")


def feeds(cell):
    return spot(cell) == "job" or spot(cell) == "end" and code(cell) == "out:spent"


def nature(cell, near):
    known = NATURES.get(code(cell))
    if known:
        return known
    if about(cell).element == "Revenue":
        return "earned"
    if about(cell).element == "Custody":
        return "custody"
    return "bought" if near in ("stock", "plant", "right") else "paid"


def split(total, weights):
    whole, seen, given, out = sum(weights), 0, 0, []
    for weight in weights:
        seen += weight
        upto = (2 * total * seen + whole) // (2 * whole)
        out.append(upto - given)
        given = upto
    return out


def alike(one, two):
    return None in (one, two) or one == two


def nearest(amount, part, whole):
    return (2 * amount * part + whole) // (2 * whole)


def clock(text):
    return None if text is None else int(text)


class Hand(NamedTuple):
    of: int
    turn: int
    units: int
    came: int


class Share(NamedTuple):
    purpose: str | None
    fellows: frozenset
    root: int


class Entry:
    given, plain, versions = {}, None, 1

    def __init__(self, row):
        self.id, self.kind, self.revision, self.corrects = row["id"], row["kind"], row["revision"], row["corrects"]
        self.time, self.known, self.evidence = clock(row["effectiveMs"]), clock(row["admittedMs"]), row["evidence"]
        self.at = {name: row["at"].get(name) for name in MARKS}
        self.moves = [Move(int(m["amount"]), self.cell(m["unit"], m["from"]), self.cell(m["unit"], m["to"]), m["basis"], m["clears"]) for m in row["moves"]]

    def cell(self, unit, side):
        takes = CHART[":".join(side["account"].split(":")[:2])].takes
        return Cell(side["account"], unit, *(side.get(name, self.at[name]) if mark in takes else None for name, mark in MARKS.items()))

    def dim(self, cell, name):
        return getattr(cell, name) if MARKS[name] in about(cell).takes else self.at[name]

    def dealer(self, cell):
        return self.at["party"] if spot(cell) == "right" else self.dim(cell, "party")

    def whose(self, source, target, name):
        for cell in (target, source):
            if MARKS[name] in about(cell).takes:
                return getattr(cell, name)
        return self.at[name]

    def near(self, source, target, name):
        return self.at[name] or getattr(target, name) or getattr(source, name)

    def what(self, cell, other):
        return item_of(cell.unit) or self.near(cell, other, "item")

    def shared(self, ways):
        out = object.__new__(Entry)
        out.__dict__.update(self.__dict__, plain=self, given={}, moves=list(self.moves))
        for at, parts in sorted(ways.items()):
            for turn, (purpose, amount) in enumerate(parts):
                move, spot_ = self.moves[at], at if turn == 0 else len(out.moves)
                move = move._replace(amount=amount, source=owned(move.source, purpose), target=owned(move.target, purpose))
                out.moves[spot_:spot_ + 1] = [move]
                out.given[spot_] = Share(purpose, frozenset(name for name, _ in parts), at)
        return out


def spoiled(cell):
    return spot(cell) == "end" and end(code(cell)) in ("lost", "wasted")


def owned(cell, purpose):
    return cell._replace(purpose=purpose) if spoiled(cell) or about(cell).element == "In" or code(cell) == "revenue:recovery" else cell


def pledged(cell):
    return about(cell).element == "Register" and tail(cell).split(":")[0] == "pledge"


def awaited(cell):
    element = about(cell).element
    return (element == "Liability" or code(cell) in AWAITED) and (element == "Register" or kind(cell) != "paper") and not pledged(cell)


def kin(cell):
    return "debts" if about(cell).element == "Liability" else "claims" if code(cell) in OWED_US else about(cell).line


class Piece(NamedTuple):
    first: int
    purpose: str | None
    amount: int
    index: int
    shown: int = 0
    own: bool = True


class Pile:
    def __init__(self):
        self.pieces, self.sign = [], 1

    def held(self, sign):
        return sum(piece.amount for piece in self.pieces) if self.sign == sign else 0

    def put(self, sign, piece):
        if piece.amount:
            self.sign, self.pieces = sign, sorted([*self.pieces, piece], key=lambda old: (old.first, old.purpose or "", old.shown, old.own, old.index))

    def take(self, amount):
        out, kept = [], []
        for piece in self.pieces:
            part = min(amount, piece.amount)
            amount -= part
            out += [piece._replace(amount=part)] * (part > 0)
            kept += [piece._replace(amount=piece.amount - part)] * (part < piece.amount)
        self.pieces = kept
        return out

    def turn(self, sign, piece):
        gone = self.take(min(piece.amount, self.held(-sign)))
        self.put(sign, piece._replace(amount=piece.amount - sum(old.amount for old in gone)))
        return gone


def netted(sums):
    whole = sum(sums)
    against = abs(sum(part for part in sums if (part > 0) != (whole > 0)))
    out = []
    for part in sums:
        size = 0 if (part > 0) != (whole > 0) else abs(part)
        less = min(size, against)
        against -= less
        out.append((size - less) if whole > 0 else less - size)
    return out


def fold(chain):
    if len(chain) == 1:
        return chain[0]
    pairs = {}
    for move in (move for entry in chain for move in entry.moves):
        pair, sign = (move.source, move.target), 1
        if pair not in pairs and pair[::-1] in pairs:
            pair, sign = pair[::-1], -1
        pairs.setdefault(pair, [0] * len(BASES))[BASES.index(move.basis)] += sign * move.amount
    said = next((entry for entry in reversed(chain) if not re.search(r"/r\d+$", entry.id)), chain[0])
    out = object.__new__(Entry)
    out.id, out.evidence, out.time, out.known = said.id, said.evidence, chain[0].time, chain[0].known
    out.kind, out.at, out.revision, out.corrects, out.versions = chain[-1].kind, chain[-1].at, chain[-1].revision, None, len(chain)
    out.moves = []
    for (source, target), sums in pairs.items():
        for basis, amount in zip(BASES, netted(sums)):
            if amount:
                way = (source, target) if amount > 0 else (target, source)
                out.moves.append(Move(abs(amount), *way, basis, None))
    return out


def stops(chain):
    groups = [list(rows) for _, rows in groupby(chain, key=lambda old: re.sub(r"/r\d+$", "", old.id))]
    out, seen, stop = [0], set(), 0
    for group in groups if len(groups) > 1 else ():
        stop += len(group)
        state, said = fold(chain[:stop]), next((old for old in reversed(group) if not re.search(r"/r\d+$", old.id)), group[-1])
        shown = set(said.evidence) - seen if not state.moves else said.evidence and all(move.basis != "asserted" for move in state.moves)
        out = ([] if shown else out) + [stop]
        seen |= set(said.evidence)
    return out[:-1]


class Pot:
    def __init__(self):
        self.parts, self.hole = defaultdict(int), 0

    @property
    def total(self):
        return sum(self.parts.values())

    def lose(self, parts):
        for key, amount in parts.items():
            self.parts[key] -= amount
            if not self.parts[key]:
                del self.parts[key]
        return parts


def share(total, parts, order):
    keys = sorted(parts, key=order)
    return {key: part for key, part in zip(keys, split(total, [parts[key] for key in keys])) if part}


def merge(*many):
    out = defaultdict(int)
    for parts in many:
        for key, amount in parts.items():
            out[key] += amount
    return out


class Twin:
    def __init__(self, rows, policy, ever=False):
        self.rows, self.policy, self.ever = rows, policy, ever
        self.start, self.stop, self.known = (int(policy["period"][key]) for key in ("fromMs", "toMs", "knownByMs"))
        self.choose([Entry(row) for row in rows])
        self.cells = {cell for entry in self.raw for move in entry.moves for cell in (move.source, move.target)}
        self.counted = any(cell.unit.startswith("unpriced:") for cell in self.every)
        self.apart = {(self.basin(cell), cell.item, cell.lot) for cell in self.every if spot(cell) == "stock" and cell.lot}
        self.lots = self.workshops()
        self.purposes()
        self.keepers = self.lockers()
        self.arrange()
        self.owned = Owners(self)
        self.entries = self.owned.shared()
        self.jobs()
        self.follow()
        self.common = Divided(self).ended()

    def choose(self, entries):
        self.said, named, chains, news = entries, {entry.id: entry for entry in entries}, defaultdict(list), defaultdict(list)
        self.every = {cell for entry in entries for move in entry.moves for cell in (move.source, move.target)}
        for entry in entries:
            first = entry
            while first.corrects:
                first = named[first.corrects]
            if (entry.time or 0) <= self.stop and (entry.known or 0) <= self.known:
                chains[first.id].append(entry)
            elif entry.known is not None and entry.known <= self.known:
                news[first.id].append(entry)
        for chain in [*chains.values(), *news.values()]:
            chain.sort(key=lambda entry: entry.revision)
        self.news = [fold(chain) for chain in news.values()]
        whole = {name: all(None not in (entry.time, entry.known) for entry in chain) for name, chain in chains.items()}
        timed = sorted((chain for name, chain in chains.items() if whole[name]), key=lambda chain: (chain[0].time, not self.toil(chain[0]), chain[0].id))
        self.raw = [entry for chain in timed for entry in chain]
        self.chains = timed
        self.entries = [fold(chain) for chain in timed]
        self.loose = [fold(chain) for name, chain in chains.items() if not whole[name]]
        self.undated = sorted(entry.id for entry in self.loose)
        self.corrections = sum(len(chain) - 1 for chain in timed if chain[0].time > self.start)

    def toil(self, entry):
        return all(about(move.target).element in ("Time", "Operator") for move in entry.moves)

    def inside(self, entry):
        return self.ever or entry.time > self.start

    def workshops(self):
        lots = {cell.lot for cell in self.every if cell.lot and (feeds(cell) or cell.account in WORKSHOPS)}
        return lots - {cell.lot for cell in self.every if code(cell) == "held:service"}

    def purposes(self):
        self.known_as = {row["id"]: row for row in self.policy["purposes"]}
        named = {entry.at["purpose"] for entry in self.entries + self.loose} | {cell.purpose for cell in self.cells}
        named |= {cell.purpose for entry in self.loose for move in entry.moves for cell in (move.source, move.target)}
        self.ids = sorted(self.known_as.keys() | {name for name in named if name})

    def idle(self):
        return int((self.policy.get("limits") or {}).get("idleMs") or WEEK)

    def path(self, name):
        out = [name]
        while name in self.known_as and self.known_as[name]["parent"]:
            name = self.known_as[name]["parent"]
            out.append(name)
        return out

    def basin(self, cell):
        return None if self.policy["pools"] == "entity" else cell.place

    def aside(self, cell):
        return code(cell) == "held:reserved" and (self.basin(cell), cell.unit.partition(":")[2], cell.lot) not in self.apart

    def shelf(self, cell):
        return ("held:free", None) if self.aside(cell) else (cell.account, cell.lot)

    def tank(self, cell):
        where, base = spot(cell), code(cell)
        if where in ("outside", "purse", "beside"):
            return None
        place, lot, purpose, party = cell.place, cell.lot, None, cell.party
        if self.aside(cell):
            return Tank(where, "held:free", "", unit(cell), place, cell.item, None, None, None)
        if where == "stock":
            base, place = "asset:stock", self.basin(cell)
        if where == "plant":
            base = "asset:plant"
        if where == "end":
            place, lot, purpose, party = None, None, cell.purpose, None
        return Tank(where, base, tail(cell), unit(cell), place, cell.item, lot, purpose, party)

    def jobs(self):
        marked = {cell.lot for cell in self.cells if cell.account.removeprefix("memo:open:") in SHELLS}
        works = {}
        counts, held, opened = defaultdict(int), {}, {}
        self.before = None
        for entry in self.entries:
            if self.before is None and self.inside(entry):
                self.before = self.running(works, counts, opened)
            for move in entry.moves:
                for cell, sign in ((move.source, -1), (move.target, 1)):
                    shell = cell.account.removeprefix("memo:open:")
                    if shell in SHELLS and shell != cell.account:
                        works.setdefault(cell.lot, SHELLS[shell])
                        counts[cell.lot] += sign * move.amount
            self.feed(entry, marked, held, opened)
        self.now = self.running(works, counts, opened)
        self.before = self.now if self.before is None else self.before

    def running(self, works, counts, opened):
        return {lot for lot, count in counts.items() if count > 0 and works[lot]} | {lot for lot, _ in opened}

    def feed(self, entry, marked, held, opened):
        def shop(cell):
            lot = entry.dim(cell, "lot")
            return None if lot in marked else (lot, None if lot else entry.dim(cell, "purpose"))
        touched = {}
        for move in entry.moves:
            for cell, sign in ((move.source, -1), (move.target, 1)):
                key = shop(cell)
                if not feeds(cell) or key is None:
                    continue
                balance = held.setdefault(key, defaultdict(int))
                balance["cr" if kind(cell) == "money" else unit(cell)] += sign * move.amount
                touched[key] = touched.get(key, False) or sign < 0 and spot(cell) == "job"
                if sign > 0:
                    opened.setdefault(key, entry.time)
        for move in entry.moves:
            if about(move.source).element == "In" and shop(move.source) in opened:
                touched[shop(move.source)] = True
        for key, yields in touched.items():
            empty = all(amount <= 0 for unit_, amount in held[key].items() if unit_ != "cr")
            if held[key]["cr"] == 0 and (yields or empty):
                held[key].clear()
                opened.pop(key, None)

    def number(self, origin):
        return self.numbers.setdefault(origin, len(self.numbers))

    def born(self, entry, source, target):
        near, tank = spot(target), self.tank(target)
        if kind(target) not in ("goods", "money"):
            return Origin(unit(target), nature(source, near), about(source).line, "", None, None, None, None)
        word = tail(target) if kind(target) == "money" and near in ("job", "end") else ""
        item = item_of(unit(target)) if kind(target) == "goods" else entry.dim(target, "item")
        return Origin(unit(target), nature(source, near), CHART[tank.code].line, word, item, entry.dim(target, "place"),
            entry.whose(source, target, "purpose"), entry.whose(source, target, "party"))

    def handed(self):
        out, loads = defaultdict(list), defaultdict(list)
        for at, entry in enumerate(self.entries):
            nets = {what: bought(entry.moves, what)[0] for what in {unit(move.target) for move in entry.moves if kind(move.target) == "goods"}}
            for turn, move in enumerate(entry.moves):
                if not goes(move) or not self.pool(move.source):
                    continue
                queue = loads[entry.dim(move.target, "party"), unit(move.target), self.station(entry, move.source)]
                queue[:] = [load for load in queue if entry.time - load["time"] <= self.idle()]
                left = min(move.amount, max(0, -nets[unit(move.target)]))
                nets[unit(move.target)] += left
                while left and queue:
                    load = queue[0]
                    part = min(left, load["left"])
                    out[entry.id, turn].append(Hand(load["at"], load["turn"], part, nearest(load["cost"], part, load["units"])))
                    left, load["left"] = left - part, load["left"] - part
                    queue[:] = queue if load["left"] else queue[1:]
            for what in nets:
                mine, rest = [turn for turn, move in enumerate(entry.moves) if unit(move.target) == what and goes(move._replace(source=move.target, target=move.source))], max(0, nets[what])
                sizes = [entry.moves[turn].amount for turn in mine]
                parts = [min(size, max(0, rest - sum(sizes[:place]))) for place, size in enumerate(sizes)]
                for turn, kept, cost in zip(mine, parts, split(max(0, bought(entry.moves, what)[1]), parts)) if rest else ():
                    if kept:
                        move = entry.moves[turn]
                        loads[entry.dim(move.source, "party"), what, self.station(entry, move.target)].append(dict(at=at, turn=turn, time=entry.time, units=kept, left=kept, cost=cost))
        return out

    def follow(self):
        self.numbers, self.pots, self.marks = {}, defaultdict(Pot), {}
        self.hands, self.came_with = self.handed(), {}
        self.found = defaultdict(list)
        for entry in self.entries:
            for move in entry.moves:
                if code(move.target) == "in:found" and kind(move.target) == "goods" and spot(move.source) == "outside":
                    near = nature(move.source, "outside")
                    self.found[move.target].append([(near, entry.dim(move.target, "place"), entry.whose(move.source, move.target, "purpose"),
                        entry.whose(move.source, move.target, "party")), move.amount, entry])
                if self.tank(move.source) is None and self.tank(move.target) is not None:
                    self.number(self.born(entry, move.source, move.target))
        self.added, self.gone, self.reach = defaultdict(int), defaultdict(int), defaultdict(set)
        self.births, self.left = defaultdict(set), defaultdict(set)
        self.carried, self.shops, self.fresh, self.moment = defaultdict(dict), defaultdict(lambda: defaultdict(int)), None, None
        self.owners, self.landed, self.firsts, self.strewn = {}, defaultdict(lambda: defaultdict(int)), None, []
        self.early, self.stays = None, defaultdict(int)
        self.bids, self.taken, self.heaps = self.offers(), defaultdict(list), defaultdict(lambda: [0, 0])
        self.divide()
        for entry in self.entries:
            if self.early is None and self.inside(entry):
                self.turn()
            self.apply(entry)
            self.learn(entry)
        if self.early is None:
            self.turn()

    def turn(self):
        holds = {tank: dict(pot.parts) for tank, pot in self.pots.items()}
        self.opening = merge(*(parts for tank, parts in holds.items() if tank.spot != "end"))
        self.early = {tank: parts for tank, parts in holds.items() if tank.spot == "end"}
        self.carried_before = {tank: dict(marks) for tank, marks in self.carried.items()}
        self.shops_before = {shop: dict(marks) for shop, marks in self.shops.items()}
        self.owners_before = dict(self.owners)
        self.stays_before = dict(self.stays)

    def term(self, entry):
        return 0 if entry.time > self.start else 1 + (self.start - entry.time) // max(1, self.stop - self.start)

    def divide(self):
        keepers = {None} | {row["id"] for row in self.policy["purposes"] if row["aim"] not in PRODUCERS}
        worked, outputs, origin, holds, gone = defaultdict(int), defaultdict(list), defaultdict(set), {}, []
        for entry in self.entries:
            self.boards(entry, origin, holds, gone)
            for at, move in enumerate(entry.moves):
                for cell, sign in ((move.target, 1), (move.source, -1)):
                    mark, shop = self.toiled(cell) or (None, None)
                    if mark and not shop[0] and mark.purpose not in keepers:
                        worked[self.term(entry), mark] += sign * move.amount
                if self.tank(move.source) == self.tank(move.target):
                    continue
                purpose = None
                if code(move.source) in WON and spot(move.target) == "goods" or (spot(move.source), spot(move.target)) == ("job", "plant"):
                    purpose = entry.whose(move.source, move.target, "purpose")
                elif self.brought(entry, move, origin, holds):
                    purpose = entry.dim(move.source, "purpose")
                if purpose:
                    goods = kind(move.target) == "goods"
                    outputs[self.term(entry), purpose].append((entry.id, at, self.cost(entry, at) if goods else move.amount, move.amount if goods else 0))
        self.presents, self.divided = defaultdict(dict), set()
        for (term, mark), amount in worked.items():
            made = outputs[term, mark.purpose]
            if amount > 0 and made:
                column = 2 if any(row[2] for row in made) else 3
                self.divided.add((term, mark))
                for row, part in zip(made, split(amount, [row[column] for row in made])):
                    if part:
                        self.presents[row[:2]][mark] = part

    def berth(self, place):
        rows, members = {row["id"]: row for row in self.policy["places"]}, {row["id"] for row in self.policy["parties"] if row["kind"] == "member"}
        row = rows.get(place)
        for _ in rows if row else ():
            if row["kind"] == "station":
                return row["id"]
            if row["kind"] == "ship" or row["parent"] in members:
                return None
            if row["parent"] not in rows:
                break
            row = rows[row["parent"]]
        return place

    def station(self, entry, cell):
        return self.berth(entry.dim(cell, "place")) or self.berth(entry.at["place"])

    def over(self, place):
        parents, out = {row["id"]: row["parent"] for row in self.policy["places"]}, [place]
        while out[-1] in parents and len(out) <= len(parents):
            out.append(parents[out[-1]])
        return set(out)

    def asked(self, item, at):
        places = defaultdict(list)
        for row in self.policy["quotes"]:
            if (row["item"], row["side"]) == (item, "ask") and int(row["price"]) and int(row["depth"] or 0) and int(row["atMs"]) <= self.known:
                places[row["place"]].append(row)
        near = {place: min((int(row["atMs"]) for row in rows), key=lambda time: (abs(time - at), time)) for place, rows in places.items()}
        fresh = int(self.policy.get("limits", {}).get("freshMs", DAY))
        return sorted((int(row["price"]), int(row["depth"])) for place, rows in places.items() for row in rows if int(row["atMs"]) == near[place] and abs(near[place] - at) <= fresh)

    def stakes(self, at):
        stands, yards, out = Counter(), defaultdict(lambda: {"goods": defaultdict(Counter), "fleet": defaultdict(Counter), "jobs": defaultdict(Counter)}), {}
        for move in (move for entry in self.entries if entry.time <= at for move in entry.moves):
            stands[move.source] -= move.amount
            stands[move.target] += move.amount
        gone = {cell.lot for cell, amount in stands.items() if amount and code(cell) == "held:away"}
        for cell, amount in stands.items():
            what = {"held:free": "goods", "held:reserved": "goods", "held:transit": "goods", "held:job": "jobs", "held:service": "fleet"}.get(code(cell)) or {"stock": "goods", "job": "jobs", "plant": "fleet"}.get(spot(cell))
            if amount and what and cell.place and cell.lot not in gone:
                ware = f"item:{cell.item}" if unit(cell) == "cr" else unit(cell).replace("unpriced:", "item:")
                key = ware if what == "goods" else (cell.lot or "", "" if cell.lot else ware) if what == "fleet" else cell.lot or ""
                yards[self.berth(cell.place) or cell.place][what][key][unit(cell)] += amount
        for place, yard in yards.items():
            market, sums = defaultdict(list), Counter()
            for ware in {ware.replace("unpriced:", "item:") for piles in yard.values() for pile in piles.values() for ware in pile} - {"cr"}:
                market[ware] = [price for price, depth in self.asked(item_of(ware), at) for _ in range(min(depth, sum(max(pile[ware], 0) for piles in yard.values() for pile in piles.values())))]

            def buy(ware, units):
                found, market[ware] = market[ware][:units], market[ware][units:]
                sums["amount"] += sum(found)
                return len(found)

            def carry(cost):
                sums["amount"] += cost
                sums["carried"] += cost

            def lie(ware, pile, cost):
                units = max(pile[ware], 0)
                rest = units - buy(ware, units)
                carry(nearest(cost, rest, units) if units else cost)
                sums[ware] += rest if not cost else nearest(pile[ware.replace("item:", "unpriced:")], rest, units) if units else 0

            for ware, pile in yard["goods"].items():
                lie(ware, pile, max(pile["cr"], 0))
            for _, pile in sorted(yard["fleet"].items(), key=lambda row: row[0]):
                units = {ware: amount for ware, amount in pile.items() if ware.startswith("item:") and amount > 0}
                if units and all(len(market[ware]) >= amount for ware, amount in units.items()):
                    for ware, amount in units.items():
                        buy(ware, amount)
                else:
                    carry(max(pile["cr"], 0))
                    sums.update(units if pile["cr"] <= 0 else {})
            for _, pile in sorted(yard["jobs"].items(), key=lambda row: row[0]):
                if pile["cr"] > 0:
                    carry(pile["cr"])
                else:
                    for ware in [ware for ware in pile if ware.startswith("item:")]:
                        lie(ware, pile, 0)
            amount, carried = sums.pop("amount", 0), sums.pop("carried", 0)
            out[place] = {"place": place, "amount": amount, "carried": carried, "unpriced": {ware: units for ware, units in sums.items() if units > 0}}
        return out

    def watches(self):
        early, out = 2 * self.start - self.stop, {}
        turns = {"now": (self.start, self.stop), **({"before": (early, self.start)} if early >= 0 and self.entries and self.entries[0].time <= early else {})}
        ended = {when: [(entry, cell, sign * move.amount) for entry in self.entries if low < entry.time <= high for move in entry.moves
            for cell, sign in ((move.source, -1), (move.target, 1))] for when, (low, high) in turns.items()}
        for name in (row["id"] for row in self.policy["purposes"] if row["aim"] == "defend"):
            ours = {when: [row for row in rows if spot(row[1]) == "end" and row[0].dim(row[1], "purpose") and name in self.path(row[0].dim(row[1], "purpose"))] for when, rows in ended.items()}
            places = {self.station(entry, cell) for rows in ours.values() for entry, cell, _ in rows} - {None}
            covers = lambda place: not places or bool(self.over(place) & places)
            out[name] = {"places": places}
            for when, (_, high) in turns.items():
                harms = [(entry, cell, amount, self.station(entry, cell)) for entry, cell, amount in ended[when] if code(cell) == "expense:loss" or code(cell) == "out:lost" and unit(cell).startswith("unpriced:")]
                near, bare = [row for row in harms if covers(row[3])], defaultdict(int)
                for _, cell, amount, _ in near:
                    bare[unit(cell)] += amount
                stakes = [stake for place, stake in self.stakes(high).items() if covers(place) and (stake["amount"] > 0 or stake["unpriced"])]
                out[name][when] = {"ownMs": sum(amount for _, cell, amount in ours[when] if code(cell) in EFFORT),
                    "used": sum(amount for _, cell, amount in ours[when] if unit(cell) == "cr" and about(cell).element == "Expense" and END.get(code(cell), "used") not in ("lost", "wasted", "unexplained")),
                    "lost": bare.pop("cr", 0), "unpriced": {what.replace("unpriced:", "item:"): amount for what, amount in bare.items() if amount},
                    "placeless": sum(row[2] for row in harms if unit(row[1]) == "cr" and row[3] is None and places), "entries": {row[0].id for row in near},
                    "stake": min(stakes, key=lambda stake: (-stake["amount"], stake["place"])) if stakes else None}
        return out

    def hold(self, cell):
        return (unit(cell), cell.place) if spot(cell) == "goods" and cell.place and self.berth(cell.place) is None else None

    def boards(self, entry, origin, holds, gone):
        while gone:
            hold, units = gone.pop()
            if hold in holds:
                holds[hold][0] -= units
                if holds[hold][0] <= 0:
                    del holds[hold]
        for move in (move for move in entry.moves if kind(move.target) == "goods"):
            source, target = self.hold(move.source), self.hold(move.target)
            if spot(move.source) == "goods" and code(move.source) not in UNDERWAY and code(move.target) in UNDERWAY:
                origin[unit(move.target), move.target.lot] |= self.came(entry, move.source, origin, holds) - {None}
            if target and source != target:
                here = self.station(entry, move.target)
                places = self.came(entry, move.source, origin, holds) if here is None and spot(move.source) == "goods" else {here}
                units, known = holds.get(target, (0, set()))
                holds[target] = [units + move.amount, known | places]
            if source and source != target:
                gone.append((source, move.amount))

    def came(self, entry, cell, origin, holds):
        if code(cell) in UNDERWAY:
            return origin.get((unit(cell), cell.lot)) or {self.berth(cell.place)}
        return holds.get(self.hold(cell), (0, {None}))[1] if self.hold(cell) else {self.station(entry, cell)}

    def brought(self, entry, move, origin, holds):
        if (spot(move.source), spot(move.target)) != ("goods", "goods") or code(move.target) in UNDERWAY or self.station(entry, move.target) is None:
            return False
        if self.hold(move.source) and self.hold(move.source) == self.hold(move.target):
            return False
        return any(place != self.station(entry, move.target) for place in self.came(entry, move.source, origin, holds))

    def change(self, entry):
        out = defaultdict(int)
        lane = lambda cell, spare: ("claim", cell.lot, cell.party) if code(cell) in OWED_US + spare else self.tank(cell)
        for move in entry.moves:
            source, target = lane(move.source, ("asset:allowance",)), lane(move.target, ())
            if source != target:
                out[source] -= move.amount
                out[target] += move.amount
        out.pop(None, None)
        return out

    def arrange(self):
        self.level, self.went = defaultdict(int), []
        for _, group in groupby(range(len(self.entries)), lambda at: self.entries[at].time):
            self.together([(at, self.change(self.entries[at])) for at in group])
        self.entries, self.chains = [self.entries[at] for at in self.went], [self.chains[at] for at in self.went]
        self.raw = [entry for chain in self.chains for entry in chain]

    def go(self, turn):
        self.went.append(turn[0])
        for lane, by in turn[1].items():
            self.level[lane] += by

    def together(self, waiting):
        while waiting:
            count = len(waiting)
            for turn in list(waiting):
                others = {lane for other in waiting if other is not turn for lane, by in other[1].items() if by > 0}
                if not any(by < 0 and lane in others for lane, by in turn[1].items()):
                    waiting.remove(turn)
                    self.go(turn)
            if len(waiting) == count:
                self.untie(waiting)

    def lacks(self, turn):
        return any(self.level[lane] < -by for lane, by in turn[1].items())

    def untie(self, waiting):
        needs = [{other for other, (_, brings) in enumerate(waiting) if any(by < 0 and brings.get(tank, 0) > 0 for tank, by in draws.items())} for _, draws in waiting]
        def reached(start):
            seen, todo = {start}, [start]
            while todo:
                new = needs[todo.pop()] - seen
                seen |= new
                todo += new
            return seen
        start = 0
        while True:
            circle = reached(start)
            outside = [at for at in sorted(circle) if start not in reached(at)]
            if not outside:
                break
            start = outside[0]
        turns = [waiting[at] for at in sorted(circle)]
        able = any(not self.lacks(turn) for turn in turns)
        for turn in turns:
            if able and self.lacks(turn):
                continue
            waiting.remove(turn)
            self.go(turn)
            if not able:
                break

    def phases(self, entry):
        moves, tanks = entry.moves, [(self.tank(move.source), self.tank(move.target)) for move in entry.moves]
        feeding = {at for at, move in enumerate(moves) if feeds(move.target)}
        shops = {(entry.dim(moves[at].target, "lot"), entry.dim(moves[at].target, "purpose")) for at in feeding}
        more = True
        while more:
            wanted = {tanks[at][0] for at in feeding}
            extra = {at for at, move in enumerate(moves) if spot(move.source) in ("stock", "goods", "plant") and tanks[at][1] is not None
                and tanks[at][0] != tanks[at][1] and tanks[at][1] in wanted} - feeding
            feeding |= extra
            more = bool(extra)
        out = []
        for at, move in enumerate(moves):
            lot, purpose = entry.dim(move.source, "lot"), entry.dim(move.source, "purpose")
            yields = any(shop[0] == lot and (lot or shop[1] == purpose) for shop in shops) and spot(move.target) in ("goods", "end")
            from_tank = spot(move.source) not in ("outside", "purse", "beside")
            out.append(1 if at in feeding else 2 if from_tank or spot(move.source) == "outside" and yields else 0)
        return out

    def apply(self, entry):
        self.begin(entry)
        phases = self.phases(entry)
        order = [[at for at, phase in enumerate(phases) if phase == wanted] for wanted in (0, 1, 2)]
        order[2].sort(key=lambda at: self.tank(entry.moves[at].target) is not None)
        rest = self.work(entry, order[0] + order[1], False)
        self.work(entry, rest + order[2], True)

    def work(self, entry, waiting, force):
        while waiting:
            later = []
            for at in waiting:
                move = entry.moves[at]
                source, target = self.tank(move.source), self.tank(move.target)
                if source is not None and source != target and self.pots[source].total < move.amount:
                    later.append(at)
                else:
                    self.step(entry, at)
            if len(later) == len(waiting):
                if not force:
                    return later
                self.step(entry, later.pop(0))
            waiting = later
        return []

    def step(self, entry, at):
        move = entry.moves[at]
        source, target = self.tank(move.source), self.tank(move.target)
        if source == target:
            return
        order = self.numbers.__getitem__
        parts, before, first = {}, 0, (0, 0)
        if source is None:
            parts = self.birth(entry, move, target)
        else:
            pot = self.pots[source]
            before = pot.total
            held = min(before, move.amount)
            short, own, mine = move.amount - held, {}, 0
            if at in entry.given and source.spot != "end":
                whose = {origin: amount for origin, amount in pot.parts.items() if origin.purpose == entry.given[at].purpose}
                mine = sum(whose.values())
                own = pot.lose(share(min(mine, held), whose, order)) if mine and held else {}
            elif target is None:
                origin = self.born(entry, move.target, move.source)
                own = pot.lose({origin: min(held, pot.parts[origin])}) if pot.parts.get(origin) else {}
            first = mine, sum(own.values())
            left = held - sum(own.values())
            parts = merge(own, pot.lose(share(left, dict(pot.parts), order)) if left else {})
            if short:
                pot.hole += short
                word = source.tail if kind(move.source) == "money" else ""
                origin = Origin(source.unit, "overdrawn", CHART[source.code].line, word, source.item or item_of(source.unit), source.place,
                    entry.whose(move.source, move.target, "purpose"), None)
                self.number(origin)
                self.grow(entry, origin, short)
                parts[origin] += short
        if source and source.spot == "end" and self.inside(entry):
            for origin in parts:
                self.reach[source, origin].add(entry.id)
        self.arrive(entry, move, target, parts)
        self.shadow(entry, at, source, target, before, first)

    def grow(self, entry, origin, amount):
        if self.inside(entry):
            self.added[origin] += amount
            self.births[origin].add(entry.id)

    def birth(self, entry, move, target):
        parts, left, queue = defaultdict(int), move.amount, self.found[move.source]
        while left and queue:
            (near, place, purpose, party), amount, first = queue[0]
            part = min(amount, left)
            origin = Origin(target.unit, near, CHART[target.code].line, "", item_of(target.unit), place, purpose, party)
            self.number(origin)
            self.grow(entry, origin, part)
            if self.inside(first) and self.inside(entry):
                self.births[origin].add(first.id)
            parts[origin] += part
            left -= part
            queue[0][1] -= part
            if not queue[0][1]:
                queue.pop(0)
        if left:
            origin = self.born(entry, move.source, move.target)
            self.grow(entry, origin, left)
            parts[origin] += left
        return parts

    def leave(self, entry, way, parts):
        if self.inside(entry):
            for origin, amount in parts.items():
                self.gone[origin, way] += amount
                self.left[origin, way].add(entry.id)

    def arrive(self, entry, move, target, parts):
        if target is None:
            word = tail(move.target) if kind(move.target) == "money" and tail(move.target) else None
            which = "unexplained" if code(move.target) == "equity:unidentified" else "returned"
            return self.leave(entry, Way(which, about(move.target).line, word, entry.dim(move.source, "item"), None, None,
                entry.whose(move.source, move.target, "purpose")), parts)
        if self.inside(entry) or target.spot != "end":
            for origin in parts:
                self.reach[target, origin].add(entry.id)
        pot = self.pots[target]
        filled = share(min(pot.hole, sum(parts.values())), parts, self.numbers.__getitem__) if pot.hole else {}
        pot.hole -= sum(filled.values())
        word = target.tail or None if kind(move.target) == "money" else None
        self.leave(entry, Way("overdrawn", CHART[target.code].line, word, target.item, target.place, None, None), filled)
        for origin, amount in parts.items():
            if amount > filled.get(origin, 0):
                pot.parts[origin] += amount - filled.get(origin, 0)

    def offers(self):
        out = defaultdict(lambda: defaultdict(list))
        rows = [{**row, **{key: int(row[key] or 0) for key in ("price", "depth", "atMs")}} for row in self.policy["quotes"]]
        for bid in (row for row in rows if row["side"] == "bid" and row["price"] and row["depth"] and row["atMs"] <= self.known):
            asks = [row for row in rows if (row["side"], row["item"]) == ("ask", bid["item"]) and 0 <= bid["atMs"] - row["atMs"] <= DAY]
            newest = {place: max(row["atMs"] for row in asks if row["place"] == place) for place in {row["place"] for row in asks}}
            left, brings, costs = bid["depth"], 0, 0
            for _, price, depth in sorted((row["place"] != bid["place"], row["price"], row["depth"]) for row in asks if row["price"] and row["atMs"] == newest[row["place"]]):
                units = min(left, depth)
                left, brings, costs = left - units, brings + units * bid["price"], costs + units * price
            if 2 * brings >= costs:
                out[bid["item"], bid["place"]][bid["atMs"]].append([bid["price"], bid["depth"]])
        return out

    def learn(self, entry):
        sold, taken = Counter(), 0
        for move in entry.moves:
            for cell, sign in ((move.source, 1), (move.target, -1)):
                if code(cell) == "revenue:goods":
                    sold[self.station(entry, cell)] += sign * move.amount
                if code(cell) in ("expense:fee", "expense:tax"):
                    taken -= sign * move.amount
                if kind(cell) in ("money", "goods") and self.pool(cell) and self.pool(move.source) != self.pool(move.target):
                    self.heaps[self.pool(cell)][kind(cell) == "goods"] -= sign * move.amount
        whole = sold.total()
        for place in (place for place, part in sold.items() if part > 0 and whole > 0):
            self.taken[place].append((entry.time, whole, max(taken, 0)))

    def pool(self, cell):
        if spot(cell) == "stock":
            return self.basin(cell), cell.item, cell.lot
        if spot(cell) == "goods" and kind(cell) == "goods" and code(cell) != IN_SERVICE:
            return self.basin(cell), item_of(cell.unit), None if self.aside(cell) else cell.lot
        return None

    def stands(self, entry, at):
        here, stays = self.pool(entry.moves[at].source), lambda move: self.pool(move.target) == self.pool(move.source)
        if stays(entry.moves[at]):
            cost, units = self.heaps[here]
            return nearest(max(cost, 0), min(entry.moves[at].amount, units), units) if units > 0 else 0
        gone = [(index, move) for index, move in enumerate(entry.moves) if self.pool(move.source) == here and not stays(move)]
        goods = [index for index, move in gone if kind(move.target) != "money"]
        return split(sum(move.amount for _, move in gone if kind(move.target) == "money"), [entry.moves[index].amount for index in goods])[goods.index(at)]

    def forgo(self, entry, at, parts):
        move, shelves = entry.moves[at], ("held:free", "held:reserved")
        place, to = self.station(entry, move.source), self.station(entry, move.target)
        carried = code(move.target) in shelves and to and to != place
        if code(move.source) not in shelves or not place or not carried and code(move.target) not in ("held:job", "held:transit", "out:used", "out:spent"):
            return {}
        looks = self.bids.get((item_of(unit(move.source)), place), {})
        look = min(looks, key=lambda time: (abs(time - entry.time), time), default=None)
        if look is None or abs(look - entry.time) > int(self.policy.get("limits", {}).get("freshMs", DAY)):
            return {}
        _, sold, taken = next((row for row in reversed(self.taken[place]) if row[0] < entry.time), (0, 1, 0))
        less = lambda amount: amount - nearest(amount, taken, sold)
        stands = self.stands(entry, at) + sum(amount for mark, amount in parts.items() if mark.carry == "forgone")
        brings, rest = 0, move.amount
        for offer in sorted(looks[look], reverse=True):
            if less(offer[0] * move.amount) <= stands:
                break
            part = min(offer[1], rest)
            offer[1] -= part
            brings, rest = brings + less(part * offer[0]), rest - part
        above = brings - nearest(stands, move.amount - rest, move.amount)
        return {self.mark("forgone", "rest", unit(move.source), entry.whose(move.source, move.target, "purpose")): above} if above > 0 else {}

    def mark(self, *words):
        mark = Mark(*words)
        self.marks.setdefault(mark, len(self.marks))
        return mark

    def shop(self, lot, purpose):
        return (lot, None) if lot in self.lots else (None, purpose)

    def credit(self, shop, mark, amount):
        self.shops[shop][mark] += amount
        if shop[0] is None:
            self.fresh[shop][mark] += amount

    def toiled(self, cell):
        if code(cell) in EFFORT:
            return self.mark("time", "available", unit(cell), cell.purpose), self.shop(cell.lot, cell.purpose)
        if code(cell) == "operator:spent":
            return self.mark("operator", "budget", unit(cell), cell.purpose), self.shop(cell.lot, cell.purpose)
        return None

    def begin(self, entry):
        if entry.time != self.moment:
            self.fresh, self.moment = defaultdict(lambda: defaultdict(int)), entry.time
        self.open_shops, self.gifts, self.drawn = set(), {}, defaultdict(int)
        self.bases = {}
        for move in entry.moves:
            if move.source.unit.startswith("unpriced:") and about(move.target).element == "In":
                self.explain(move)
            for cell, sign in ((move.target, 1), (move.source, -1)):
                mark, shop = self.toiled(cell) or (None, None)
                if mark and shop[0]:
                    self.credit(shop, mark, sign * move.amount)
                elif mark and (self.term(entry), mark) not in self.divided:
                    self.stays[mark] += sign * move.amount
        for lot in {move.source.lot for move in entry.moves if spot(move.source) == "job"}:
            inner = lambda cell: spot(cell) == "job" and cell.lot == lot
            self.bases[lot] = sum(pot.total for tank, pot in self.pots.items() if tank.spot == "job" and tank.lot == lot) \
                + sum(move.amount for move in entry.moves if inner(move.target) and not inner(move.source))

    def explain(self, move):
        wanted, left = "item:" + move.source.unit.removeprefix("unpriced:"), move.amount
        for tank in self.shelves(wanted):
            if tank.lot != self.shelf(move.source)[1] or move.source.place not in (None, tank.place):
                continue
            for mark in sorted(self.carried[tank], key=self.marks.get):
                if mark.carry == "unpriced" and mark.unit == wanted and left:
                    part = min(left, self.carried[tank][mark])
                    left -= part
                    self.lessen(self.carried[tank], {mark: part})

    def shelves(self, wanted):
        return sorted((tank for tank in list(self.carried) if tank.spot == "goods" and tank.unit == wanted), key=self.first_seen)

    def lessen(self, marks, parts):
        for mark, amount in parts.items():
            marks[mark] -= amount
            if not marks[mark]:
                del marks[mark]

    def shadow(self, entry, at, source, target, before, first):
        move = entry.moves[at]
        left, right = spot(move.source), spot(move.target)
        goods = "goods" in (kind(move.source), kind(move.target))
        if not goods and kind(move.target) != "money":
            return
        if not goods and source is None:
            if right == "stock" and not self.counted:
                self.billed(entry, move.target)
            return
        eaten = self.eater(entry, move.source, move.source) if goods and left == "end" else None
        if eaten:
            parts = self.recall(eaten, unit(move.source), move.amount)
        else:
            parts = self.release(source, move.amount, before, entry.given.get(at), first, self.hands.get((entry.id, at), ())) if source is not None else {}
        shop = self.leaving(entry, at)
        if shop:
            self.hand_out(entry, shop)
            parts = merge(parts, self.gifts.pop(at, {}))
        parts = merge(parts, self.presents.pop((entry.id, at), {}))
        if not goods and right == "plant" and left != "plant" and self.inside(entry):
            things = [other for other in entry.moves if code(other.target) == IN_SERVICE and spot(other.source) == "outside"
                and unit(other.target) == f"item:{move.target.item}" and alike(other.target.lot, move.target.lot)]
            for other in things[:1]:
                self.behind((entry.whose(other.source, other.target, "purpose"), nature(other.source, "goods"), unit(other.target)), 1, parts)
        if goods and left == "outside":
            near, purpose = nature(move.source, right), entry.whose(move.source, move.target, "purpose")
            through = code(move.source) in WON and any(mark.carry == "unpriced" for mark in parts)
            free = 0 if through else self.blank(entry, move) if self.counted else 0 if self.priced(entry, unit(move.target)) else move.amount
            if right == "goods":
                self.land(entry, at, (purpose, near, unit(move.target)), 1, free, parts)
            if free:
                parts = merge(parts, {self.mark("unpriced", near, unit(move.target), purpose): free})
            self.came_with[entry.id, at] = parts
        if goods and left == "goods":
            parts = merge(parts, self.forgo(entry, at, parts))
        if goods and left == "goods" and right == "outside":
            free = sum(amount for mark, amount in parts.items() if mark.carry == "unpriced" and mark.unit == unit(move.target))
            self.land(entry, at, (entry.whose(move.target, move.source, "purpose"), nature(move.target, left), unit(move.target)), -1, free, parts)
        self.strew(entry, at, source, target, parts)
        self.settle(entry, move, target, parts)

    def strew(self, entry, at, source, target, parts):
        move = entry.moves[at]
        for tank, cell, sign in ((source, move.source, -1), (target, move.target, 1)):
            if tank and tank.spot == "end" and (not tank.purpose or spoiled(cell) or code(cell) == "expense:shrinkage"):
                self.strewn += [(entry.id, at, cell, mark, sign * amount) for mark, amount in parts.items() if mark.carry == "unpriced"]

    def settle(self, entry, move, target, parts):
        shop = self.eater(entry, move.target, move.source)
        if shop and shop[0]:
            self.owners[shop[0]] = entry.whose(move.target, move.source, "purpose")
        if not parts:
            return
        if shop:
            for mark, amount in parts.items():
                self.credit(shop, mark, amount)
        elif target is None:
            for mark, amount in parts.items():
                if mark.carry != "forgone" and not (mark.carry == "unpriced" and mark.unit == unit(move.source)):
                    self.credit((None, entry.whose(move.target, move.source, "purpose")), mark, amount)
        else:
            self.carried[target] = dict(merge(self.carried[target], parts))

    def leaving(self, entry, at):
        move = entry.moves[at]
        left, right = spot(move.source), spot(move.target)
        if self.tank(move.source) == self.tank(move.target):
            return None
        if right == "goods" and left in ("goods", "outside"):
            stays = code(move.source) in ("held:reserved", "held:job") if left == "goods" else code(move.source) not in WON
            lot = entry.dim(move.source, "lot")
            return None if stays and lot in self.lots else self.shop(lot, entry.dim(move.source, "purpose"))
        return (move.source.lot, None) if left == "job" and right in ("end", "plant", "job") else None

    def release(self, tank, amount, before, given, first, hands):
        held, marks = min(amount, before), self.carried[tank]
        if not held:
            return {}
        if hands and held < before:
            back = {}
            for hand in hands:
                bought = self.entries[hand.of]
                for mark, whole in self.came_with[bought.id, hand.turn].items():
                    part = min(nearest(whole, hand.units, bought.moves[hand.turn].amount), marks.get(mark, 0))
                    self.lessen(marks, {mark: part} if part else {})
                    back[mark] = back.get(mark, 0) + part
            known = sum(hand.units for hand in hands)
            return merge(filled(back), self.release(tank, max(0, held - known), before - known, given, first, ()))
        given = given if tank.spot != "end" else None
        own = {mark: whole for mark, whole in marks.items() if given and mark.purpose == given.purpose}
        others = {mark: whole for mark, whole in marks.items() if mark not in own and not (given and mark.purpose in given.fellows)}
        ours = lambda carry, what, whole: min(nearest(whole, first[1], first[0]) if first[0] else 0, first[1] if (carry, what) == ("unpriced", tank.unit) else whole)
        parts = dict(marks) if held == before else {**self.portions(own, ours), **self.portions(others, lambda carry, what, whole: nearest(whole, held, before))}
        self.lessen(marks, parts)
        return {mark: part for mark, part in parts.items() if part}

    def portions(self, marks, size):
        groups, out = defaultdict(dict), {}
        for mark in sorted(marks, key=self.marks.get):
            groups[mark.carry, mark.unit][mark] = marks[mark]
        for (carry, what), parts in groups.items():
            gone = size(carry, what, sum(parts.values()))
            out.update(zip(parts, split(gone, list(parts.values()))) if gone else ())
        return {mark: part for mark, part in out.items() if part}

    def eater(self, entry, cell, other):
        if feeds(cell):
            return self.shop(cell.lot, entry.whose(cell, other, "purpose"))
        if code(cell) != "out:used" or kind(cell) != "goods" or cell.lot not in self.lots:
            return None
        paid = any(kind(move.target) == "money" and spot(move.source) == "stock" and spot(move.target) == "end" and f"item:{move.source.item}" == unit(cell)
            for move in entry.moves)
        return None if paid else (cell.lot, None)

    def recall(self, shop, wanted, amount):
        out = {}
        for mark in sorted(self.shops[shop], key=self.marks.get):
            part = min(amount, self.shops[shop][mark]) if mark.carry == "unpriced" and mark.unit == wanted else 0
            if part > 0:
                self.shops[shop][mark] -= part
                amount -= part
                out[mark] = part
        return out

    def hand_out(self, entry, shop):
        if shop in self.open_shops:
            return
        self.open_shops.add(shop)
        takers = [at for at in range(len(entry.moves)) if self.leaving(entry, at) == shop]
        waits = shop[0] or any(code(entry.moves[at].source) in WON for at in takers)
        content = {mark: held if waits else min(held, self.fresh[shop][mark]) for mark, held in self.shops[shop].items()}
        content = {mark: held for mark, held in content.items() if held > 0}
        goods = {at: spot(entry.moves[at].target) == "goods" for at in takers}
        costs = [self.cost(entry, at, shop[0]) if goods[at] else entry.moves[at].amount for at in takers]
        leaving = sum(costs)
        weights = costs if leaving else [entry.moves[at].amount for at in takers]
        base = self.bases.get(shop[0], 0)
        whole = shop[0] is None or not leaving or leaving >= base
        for mark, gone in self.portions(content, lambda carry, what, held: held if whole else nearest(held, leaving, base)).items():
            for at, part in zip(takers, split(gone, weights)):
                if part:
                    self.gifts.setdefault(at, {})[mark] = part
            self.credit(shop, mark, -gone)

    def cost(self, entry, at, lot=None):
        goods = entry.moves[at]
        near, wanted = (spot(goods.source), spot(goods.target)), unit(goods.target)
        like = [index for index, move in enumerate(entry.moves) if unit(move.target) == wanted and (spot(move.source), spot(move.target)) == near]
        money = [move for move in entry.moves if kind(move.target) == "money" and (lot is None or spot(move.source) == "job" and move.source.lot == lot)]
        side = "target" if near[1] == "goods" else "source"
        total = sum(move.amount for move in money if spot(getattr(move, side)) == "stock" and f"item:{getattr(move, side).item}" == wanted)
        return split(total, [entry.moves[index].amount for index in like])[like.index(at)]

    def worth(self, entry, at):
        thing = entry.moves[at]
        if IN_SERVICE not in (code(thing.source), code(thing.target)):
            return self.cost(entry, at)
        here, there = ("target", "source") if spot(thing.target) == "goods" else ("source", "target")
        wanted, lot = unit(thing.target), getattr(thing, here).lot
        sign = lambda cell: spot(cell) == "plant" and f"item:{cell.item}" == wanted and alike(cell.lot, lot)
        total = sum((sign(getattr(move, here)) - sign(getattr(move, there))) * move.amount for move in entry.moves if kind(move.target) == "money")
        like = [index for index, move in enumerate(entry.moves) if unit(move.target) == wanted and IN_SERVICE in (code(move.source), code(move.target))
            and spot(getattr(move, here)) == "goods" and spot(getattr(move, there)) == spot(getattr(thing, there)) and alike(getattr(move, here).lot, lot)]
        return split(max(total, 0), [entry.moves[index].amount for index in like])[like.index(at)]

    def priced(self, entry, wanted):
        for move in entry.moves:
            if kind(move.target) != "money" or spot(move.target) in ("purse", "outside"):
                continue
            if spot(move.source) == "stock" and (spot(move.target) not in ("stock", "plant") or move.source.item == move.target.item):
                continue
            item = entry.dim(move.target, "item")
            if f"item:{item}" == wanted or item is None and spot(move.target) == "stock":
                return True
        return False

    def blank(self, entry, move):
        wanted, left = "unpriced:" + unit(move.target).removeprefix("item:"), move.amount
        for index, other in enumerate(entry.moves):
            same = other.target.unit == wanted and other.source.account == move.source.account and self.shelf(other.target) == self.shelf(move.target) \
                and other.source[2:] == move.source[2:] and other.target.place in (None, move.target.place)
            if same and left:
                part = min(left, other.amount - self.drawn[index])
                self.drawn[index] += part
                left -= part
        return move.amount - left

    def billed(self, entry, stock):
        wanted = f"item:{stock.item}"
        if stock.item is None or any(unit(move.target) == wanted for move in entry.moves):
            return
        for tank, marks in self.carried.items():
            if tank.spot == "goods" and tank.unit == wanted and tank.place == stock.place:
                for mark in [mark for mark in marks if (mark.carry, mark.nature, mark.unit) == ("unpriced", "bought", wanted)]:
                    del marks[mark]

    def land(self, entry, at, key, sign, free, parts):
        if not self.inside(entry):
            return
        row = self.landed[key]
        row["amount"] += sign * entry.moves[at].amount
        row["cost"] += sign * self.worth(entry, at)
        row["unpriced"] += sign * free
        self.behind(key, sign, parts)

    def behind(self, key, sign, parts):
        row = self.landed[key]
        for mark, amount in parts.items():
            if mark.carry == "time":
                row["timeMs"] += sign * amount
            if mark.carry == "unpriced" and mark.unit != key[2]:
                row["restsOn", mark.unit] += sign * amount

    def first_seen(self, tank):
        if self.firsts is None:
            tanks = [self.tank(cell) for entry in self.said for move in entry.moves for cell in (move.source, move.target)]
            self.firsts = {}
            for known in tanks:
                self.firsts.setdefault(known, len(self.firsts))
        return self.firsts[tank]

    def balances(self):
        opening, closing = defaultdict(int), defaultdict(int)
        for entry in self.entries:
            for move in entry.moves:
                for cell, sign in ((move.source, -1), (move.target, 1)):
                    closing[cell] += sign * move.amount
                    if not self.inside(entry):
                        opening[cell] += sign * move.amount
        return opening, closing

    def totals(self):
        opening, closing = self.balances()
        sources, ends = defaultdict(int), defaultdict(int)
        for cell in closing:
            where, base, line = spot(cell), code(cell), about(cell).line
            grown = closing[cell] - opening[cell]
            if base == "equity:unidentified" or where == "beside":
                continue
            if about(cell).element == "Liability":
                word = "lent" if base == "liability:borrowed" else "owed"
                settled = "paid-out" if base in ("liability:borrowed", "liability:interest", "liability:declared") else "settled"
                (sources if grown < 0 else ends)[unit(cell), word if grown < 0 else settled, line] += abs(grown)
            elif where == "end":
                ends[unit(cell), end(base), line] += grown
            elif where == "outside":
                sources[unit(cell), nature(cell, "purse"), line] -= grown
            else:
                sources[unit(cell), "opening", line] += opening[cell]
                ends[unit(cell), "held", line] += closing[cell]
        for entry in self.entries:
            for move in entry.moves if self.inside(entry) else ():
                besides = [spot(cell) == "beside" for cell in (move.source, move.target)]
                for cell, beside, sign in zip((move.source, move.target), besides, (1, -1)):
                    if beside and not all(besides):
                        sources[unit(cell), "custody", about(cell).line] += sign * move.amount
        for outward, before, after, _, _ in self.roots():
            (ends if outward else sources)["cr", "unexplained", "unidentified"] += after - before
        return filled(sources), filled(ends)

    def roots(self):
        rows = {}
        for clearing in (False, True):
            for entry in self.raw:
                for index, move in enumerate(entry.moves):
                    sides = [code(cell) == "equity:unidentified" for cell in (move.source, move.target)]
                    if sum(sides) != 1 or bool(move.clears) != clearing:
                        continue
                    row = rows.setdefault(move.clears or f"{entry.id}:{index}", [sides[1], 0, 0, entry, move])
                    change = -move.amount if clearing else move.amount
                    row[2] += change
                    row[1] += 0 if self.inside(entry) else change
        return rows.values()

    def node(self, cell):
        shown = cell.item or (item_of(unit(cell)) if kind(cell) == "goods" else None)
        return cell.account, unit(cell), cell.place, shown, cell.lot, cell.party

    def nodes(self):
        out, touched = defaultdict(lambda: [0, 0, 0, 0]), set()
        for entry in self.entries:
            for move in entry.moves:
                for cell, way in ((move.source, -1), (move.target, 1)):
                    row, key = out[self.node(cell)], self.node(cell)
                    lasting = code(cell) == "equity:unidentified" if spot(cell) in ("end", "outside") else kind(cell) != "paper"
                    sign = -way if about(cell).element == "Liability" or spot(cell) == "outside" or code(cell) == "custody:owner" else way
                    if self.inside(entry):
                        row[0 if way > 0 else 1] += move.amount
                        if kind(move.target) != "paper":
                            touched.add(key)
                    elif lasting:
                        row[2] += sign * move.amount
                    if lasting:
                        row[3] += sign * move.amount
        return {key: tuple(row) for key, row in out.items() if key in touched or row[2] or row[3]}

    def edges(self):
        out = {}
        for entry in filter(self.inside, self.entries):
            for move in entry.moves:
                if kind(move.target) == "paper":
                    continue
                near = {name: entry.near(move.source, move.target, name) for name in ("place", "lot", "party")}
                whose = {name: entry.whose(move.source, move.target, name) for name in ("purpose", "actor")}
                key = (self.node(move.source), self.node(move.target), entry.kind, near["place"], whose["purpose"], near["lot"], whose["actor"], near["party"])
                row = out.setdefault(key, {"amount": 0, "evidenced": 0, "first": entry.time, "last": entry.time, "basis": defaultdict(int), "entries": set()})
                row["amount"] += move.amount
                row["evidenced"] += move.amount if entry.evidence else 0
                row["last"] = entry.time
                row["basis"][move.basis] += move.amount
                row["entries"].add(entry.id)
        return out

    def ways(self):
        out = defaultdict(lambda: [0, set()])
        for (origin, way), amount in self.gone.items():
            out[origin, way][0] += amount
            out[origin, way][1] |= self.left[origin, way]
        for tank in self.pots.keys() | self.early.keys():
            word = tank.tail or None if tank.unit == "cr" else None
            line = CHART[tank.code].line
            way = Way(end(tank.code), line, word, tank.item, None, None, tank.purpose) if tank.spot == "end" else Way("held", line, word, tank.item, tank.place, tank.lot, None)
            now, before = self.pots[tank].parts, self.early.get(tank, {})
            for origin in now.keys() | before.keys():
                if now.get(origin, 0) != before.get(origin, 0):
                    out[origin, way][0] += now.get(origin, 0) - before.get(origin, 0)
                    out[origin, way][1] |= self.reach[tank, origin]
        return {key: (amount, frozenset(entries)) for key, (amount, entries) in out.items() if amount}

    def origins(self):
        ways = self.ways()
        out = {}
        for origin in self.numbers:
            row = {way: found for (known, way), found in ways.items() if known == origin}
            if row or self.opening.get(origin) or self.added.get(origin):
                out[origin.key()] = (self.opening.get(origin, 0), self.added.get(origin, 0), row)
        return out

    def lines(self):
        out = defaultdict(lambda: [0, set()])
        for entry in filter(self.inside, self.entries):
            for move in entry.moves:
                for cell, sign in ((move.source, -1), (move.target, 1)):
                    element = about(cell).element
                    if element not in ("Revenue", "Expense", "Time", "Operator") + (("Out",) if kind(cell) == "goods" else ()) or spot(cell) == "outside" and element != "Revenue":
                        continue
                    gone = end(code(cell))
                    side = "back" if element == "Revenue" else "lost" if gone in ("lost", "wasted") else "unexplained" if gone == "unexplained" else "in"
                    item = entry.dim(cell, "item") if kind(cell) == "money" else item_of(unit(cell))
                    word = tail(cell) or None if kind(cell) == "money" else None
                    row = out[entry.dim(cell, "purpose"), side, about(cell).line, word, unit(cell), item]
                    row[0] += (-sign if element == "Revenue" else sign) * move.amount
                    row[1].add(entry.id)
        return {key: (amount, frozenset(entries)) for key, (amount, entries) in out.items() if amount}

    def inputs(self):
        out = defaultdict(int)
        for tank in self.carried.keys() | self.carried_before.keys():
            if tank.spot == "end":
                now, before = self.carried.get(tank, {}), self.carried_before.get(tank, {})
                for mark in now.keys() | before.keys():
                    out[tank.purpose, mark] += now.get(mark, 0) - before.get(mark, 0)
        for shops, owners, running, sign in ((self.shops, self.owners, self.now, 1), (self.shops_before, self.owners_before, self.before, -1)):
            for (lot, purpose), marks in shops.items():
                for mark, amount in marks.items() if lot is None or lot not in running else ():
                    owner = purpose if lot is None else mark.purpose if mark.carry in ("time", "operator") else owners.get(lot)
                    out[owner, mark] += sign * amount
        for stays, sign in ((self.stays, 1), (self.stays_before, -1)):
            for mark, amount in stays.items():
                out[mark.purpose, mark] += sign * amount
        return {key: amount for key, amount in out.items() if amount}

    def into(self):
        out = defaultdict(int)
        for entry in filter(self.inside, self.entries):
            for move in entry.moves:
                if kind(move.target) == "money" and spot(move.target) == "job" and spot(move.source) != "job":
                    word = move.target.account.removeprefix("asset:plant:building:").removeprefix("asset:wip:")
                    out[entry.whose(move.source, move.target, "purpose"), "goods" if ":" in word else word, move.source.item] += move.amount
        return filled(out)

    def works(self):
        lines, inputs, ways, into = self.lines(), self.inputs(), self.ways(), self.into()
        out = {}
        for name in [*self.ids, None]:
            mine = {key[1:]: found for key, found in lines.items() if key[0] == name}
            sums = {side: sum(found[0] for key, found in mine.items() if key[0] == side and key[3] == "cr") for side in ("back", "in", "lost", "unexplained")}
            paid = defaultdict(int)
            for (origin, way), (amount, _) in ways.items():
                if origin.unit == "cr" and way.purpose == name and way.line in SPENT:
                    paid[origin.purpose, "cr"] += amount
            for (owner, mark), amount in inputs.items():
                if owner == name and mark.carry in ("time", "operator"):
                    paid[mark.purpose, mark.unit] += amount
            free = {(mark.purpose, mark.unit, mark.nature): amount for (owner, mark), amount in inputs.items() if owner == name and mark.carry == "unpriced"}
            above = {(mark.purpose, item_of(mark.unit)): amount for (owner, mark), amount in inputs.items() if owner == name and mark.carry == "forgone"}
            made = {key[1:]: dict(filled(row)) for key, row in self.landed.items() if key[0] == name and row["amount"]}
            out[name] = {
                "lines": mine, "full": filled(paid), "unpriced": free, "above": above, "forgone": sum(above.values()), "made": made, "into": {key[1:]: amount for key, amount in into.items() if key[0] == name},
                "back": sums["back"], "used": sums["in"], "lost": sums["lost"], "unexplained": sums["unexplained"],
                "result": sums["back"] - sums["in"] - sums["lost"] - sums["unexplained"],
                "ownMs": sum(found[0] for key, found in mine.items() if key[1] in ("working", "travelling", "waiting")),
                "idleMs": sum(found[0] for key, found in mine.items() if key[1] in ("idle", "offline")),
                "fullMs": sum(amount for (_, unit_), amount in paid.items() if unit_ == "ms"),
                "capital": sum(amount for (origin, way), (amount, _) in ways.items() if origin.unit == "cr" and origin.purpose == name and way.end == "held"),
                "shared": self.shared(name, name)}
        return out

    def shared(self, name, up):
        return sum(amount for (owner, root), amount in self.common.items() if owner == name and not (root and up in self.path(root)))

    def rolled(self, works):
        sums = {name: defaultdict(int) for name in works}
        for name, row in works.items():
            for up in self.path(name) if name else [None]:
                for key in ROLLED:
                    sums[up][key] += row[key]
                sums[up]["shared"] += self.shared(name, up)
                for (_, unit_, _), amount in row["unpriced"].items():
                    sums[up]["unpriced", unit_] += amount
                sums[up]["purposes"] += 1
        return {name: filled(row) for name, row in sums.items()}

    def spans(self):
        first = self.entries[0].time if self.entries else 0
        lasts = lambda name: self.known_as.get(name, {"level": "order"})["level"] in ("order", "project")
        older = {name for name, row in self.known_as.items() if row["revisions"] and int(row["revisions"][0]["effectiveMs"]) < first}
        begun, early = {}, set()
        for entry in self.entries + self.loose:
            dated = None not in (entry.time, entry.known)
            before = any(time is not None and time <= self.start for time in ([entry.time] if dated else [entry.time, entry.known]))
            for move in entry.moves:
                names = {entry.whose(move.source, move.target, "purpose")} | {cell.purpose for cell in (move.source, move.target) if cell.purpose}
                if any(code(cell) in ("equity:opening", "in:opening") for cell in (move.source, move.target)):
                    older |= names - {None}
                for up in (up for name in names for up in (self.path(name) if name else [None])):
                    if before:
                        early.add(up)
                    if dated and (lasts(up) or not before):
                        begun[up] = min(begun.get(up, entry.time), entry.time)
        return begun, {name for name in early if name in self.known_as and lasts(name)}, {up for name in older for up in self.path(name)}

    def to_date(self, judged, begun):
        if not judged:
            return {}, {}, {}
        life = Twin(self.rows, self.policy, ever=True)
        works = life.works()
        sums = life.rolled(works)
        return {name: {key: amount for key, amount in sums.get(name, {}).items() if key not in ("capital", "purposes")} for name in judged}, \
            {(name, "start", what): found for (name, what), found in Again(life).found().items() if name in judged}, \
            {(name, "start", what): found for (name, what), found in Astray(life, works, begun).found().items() if name in judged}

    def pilots(self):
        out = defaultdict(lambda: {"back": 0, "cost": 0, "recordedMs": 0, "idleMs": 0, "purposes": defaultdict(int), "entries": set()})
        crews = defaultdict(set)
        for entry in filter(self.inside, self.entries):
            for move in entry.moves:
                crews[entry.whose(move.source, move.target, "purpose")] |= {self.doer(entry, move, entry.whose(move.source, move.target, "actor"))} - {None}
                for cell, sign in ((move.source, -1), (move.target, 1)):
                    element, pilot = about(cell).element, self.doer(entry, move, entry.dim(cell, "actor"))
                    counted = element == "Revenue" or spot(cell) == "end" and element in ("Expense", "Time", "Operator", "Outcome")
                    if not pilot or not counted:
                        continue
                    row = out[pilot]
                    row["entries"].add(entry.id)
                    if element in ("Revenue", "Expense"):
                        row["back" if element == "Revenue" else "cost"] += move.amount * (-sign if element == "Revenue" else sign)
                    if element == "Time":
                        row["recordedMs"] += sign * move.amount
                        row["idleMs"] += sign * move.amount if code(cell) in REST else 0
                        if code(cell) not in REST:
                            row["purposes"][entry.dim(cell, "purpose")] += sign * move.amount
        return {pilot: {**row, "purposes": {name: (amount, crews[name] == {pilot}) for name, amount in filled(row["purposes"]).items()}} for pilot, row in out.items()}

    def sure(self, chain, entry, at):
        move, turns = entry.moves[at], stops(chain)
        if not turns:
            return move.amount if entry.evidence and move.basis != "asserted" else 0
        way = (move.source, move.target)
        holds = lambda moves: sum(other.amount * (((other.source, other.target) == way) - ((other.target, other.source) == way)) for other in moves)
        least = min(holds(fold(chain[:stop]).moves) if stop else 0 for stop in [*turns, len(chain)])
        return min(max(least - sum(other.amount for other in entry.moves[:at] if (other.source, other.target) == way), 0), move.amount)

    def results(self):
        sums = defaultdict(lambda: [0, 0, 0, 0])
        for chain, entry in zip(self.chains, self.entries):
            lately = self.start - (self.stop - self.start) < entry.time <= self.start
            for index, move in enumerate(entry.moves):
                for cell, sign in ((move.source, -1), (move.target, 1)):
                    if kind(cell) != "metric" or spot(cell) != "end":
                        continue
                    shown = self.sure(chain, entry, index) if code(cell) == "outcome:achieved" else 0
                    row = sums[entry.dim(cell, "purpose"), unit(cell)]
                    for at, amount in enumerate((shown * self.inside(entry), shown, shown * lately, (move.amount - shown) * self.inside(entry))):
                        row[at] += sign * amount
        reaches = bool(self.entries) and self.entries[0].time <= self.start - (self.stop - self.start)
        goals = {(name, f"metric:{goal['metric']}"): int(goal["amount"]) for name, row in self.known_as.items() for goal in row["goals"] if int(goal["amount"])}
        out = {}
        for name, metric in {*sums, *goals}:
            below = [row for (other, same), row in sums.items() if same == metric and (name == other if name is None or other is None else name in self.path(other))]
            amount, total, before = (sum(row[at] for row in below) for at in range(3))
            before, goal = before if reaches else None, goals.get((name, metric))
            lowered = before - goal if goal and before is not None and before > goal else None
            own, ever, _, told_only = sums.get((name, metric), (0, 0, 0, 0))
            out[name, metric] = own, ever, told_only, amount, total, before, goal, lowered
        return out

    def cuts(self):
        out = {name: defaultdict(lambda: defaultdict(int)) for name in CUTS}
        for entry in filter(self.inside, self.entries):
            for move in entry.moves:
                for cell, sign in ((move.source, -1), (move.target, 1)):
                    element, gone = about(cell).element, end(code(cell))
                    if element == "Revenue":
                        side, sign = "back", -sign
                    elif element == "Expense":
                        side = "lost" if gone in ("lost", "wasted") else "unexplained" if gone == "unexplained" else "used"
                    elif code(cell) in EFFORT:
                        side = "workMs"
                    else:
                        continue
                    for name, mark in CUTS.items():
                        out[name][self.doer(entry, move, entry.dim(cell, mark)) if name == "pilot" else entry.dim(cell, mark)][side] += sign * move.amount
        span, held = max(1, self.stop - self.start), defaultdict(int)
        for cell, amount in self.balances()[0].items():
            held[cell] += amount * span
        for entry in filter(self.inside, self.entries):
            for move in entry.moves:
                held[move.source] -= move.amount * (self.stop - entry.time)
                held[move.target] += move.amount * (self.stop - entry.time)
        owners = self.keepers
        for pilot in set(owners.values()):
            out["pilot"][pilot]["placed"] = 1
        for sums, side in ((self.balances()[1], "capital"), (held, "average")):
            for cell, amount in sums.items():
                for name, mark in CUTS.items() if about(cell).element == "Asset" and amount else ():
                    out[name][owners.get(cell.place) if name == "pilot" else getattr(cell, mark)][side] += amount
        for row in (row for rows in out.values() for row in rows.values() if "average" in row):
            row["average"] = nearest(abs(row["average"]), 1, span) * (1 if row["average"] > 0 else -1)
        return {name: {key: filled(row) for key, row in rows.items()} for name, rows in out.items()}

    def lockers(self):
        pilots = {cell.actor for cell in self.every} | {entry.at["actor"] for entry in self.entries} | {row["id"] for row in self.policy["parties"] if row["kind"] == "member"}
        above, out = {row["id"]: row["parent"] for row in self.policy["places"]}, {}
        for place in above:
            chain = [place]
            while above.get(chain[-1]) and above[chain[-1]] not in chain:
                chain.append(above[chain[-1]])
            out.update({place: name for name in chain[::-1] if name in pilots})
        return out

    def doer(self, entry, move, named):
        if any(self.noted(*ends) for ends in ((move.source, move.target), (move.target, move.source))):
            return self.keepers.get((move.source if about(move.source).element in ("Asset", "Held") or spot(move.source) == "purse" else move.target).place)
        if named or entry.at["actor"] or any(cell.actor for other in entry.moves for cell in (other.source, other.target)):
            return named
        keeper = lambda other: self.keepers.get(other.source.place) if spot(other.source) in ("purse", "stock", "job", "plant", "goods") else None
        found = {keeper(other) for other in entry.moves} - {None}
        return min(found) if len(found) == 1 else keeper(move)

    def noted(self, cell, other):
        written = code(cell) in ("expense:shrinkage", "expense:credit") or code(cell) == "expense:impairment" and tail(cell).split(":")[0] != "disposal"
        return written or code(cell) in ("equity:unidentified", "in:found", "out:missing") and about(other).element in ("Asset", "Held")

    def charges(self):
        direct, early = (defaultdict(lambda: [0, 0]) for _ in range(2))
        for entry in self.entries:
            for move in (move for at, move in enumerate(entry.moves) if at not in entry.given):
                name = entry.whose(move.source, move.target, "purpose")
                more = [self.charge(move.source, move.target, move.amount), 0]
                for cell, sign in ((move.source, -1), (move.target, 1)):
                    if code(cell) == "memo:committed" and move.target.unit == "cr":
                        more[1] += sign * move.amount
                for sums in (direct,) if self.inside(entry) else (direct, early):
                    sums[name] = [a + b for a, b in zip(sums[name], more)]
        return direct, early

    def charge(self, source, target, amount):
        if kind(target) != "money":
            return 0
        pays = lambda cell: spot(cell) == "purse" or code(cell) == "equity:unidentified" and spot(cell) == "outside"
        harm = lambda cell, other: code(cell) in ("expense:loss", "expense:impairment", "expense:shrinkage") or code(cell) == "expense:credit" and code(other) in CLAIMS
        spends = lambda cell, other: about(cell).element == "Expense" and not harm(cell, other)
        if pays(source) and (spot(target) in ("stock", "job", "plant", "right") or spends(target, source)):
            return amount
        return -amount if spends(source, target) and pays(target) else 0

    def in_force(self, name):
        found = [row for row in self.known_as.get(name, {}).get("revisions", []) if int(row["effectiveMs"]) <= self.stop and int(row["admittedMs"]) <= self.known]
        return found[-1] if found else None

    def answers(self, name, entry):
        for up in self.path(name) if name else []:
            rules = [row for row in self.known_as.get(up, {}).get("revisions", []) if int(row["effectiveMs"]) <= entry.time and int(row["admittedMs"]) <= entry.known]
            if rules:
                return up, rules[-1]["officer"]
        return None, None

    def fees(self):
        paid, hours = defaultdict(int), defaultdict(int)
        purse = lambda cell: code(cell) in ("asset:cash", "asset:restricted")
        for entry in filter(self.inside, self.entries):
            for move in entry.moves:
                up, officer = self.answers(entry.whose(move.source, move.target, "purpose"), entry)
                if up and kind(move.target) == "money" and purse(move.source) and not purse(move.target) and entry.whose(move.source, move.target, "party") == officer:
                    paid[up, officer] += move.amount
                for cell, sign in ((move.source, -1), (move.target, 1)):
                    up, officer = self.answers(entry.dim(cell, "purpose"), entry)
                    if up and code(cell) in EFFORT and entry.dim(cell, "actor") == officer:
                        hours[up, officer] += sign * move.amount
        return {key: (amount, hours[key]) for key, amount in paid.items()}

    def mandates(self):
        (direct, early), fees = self.charges(), self.fees()
        out = {}
        for name in self.known_as:
            rule = self.in_force(name)
            if not rule:
                continue
            below = [child for child in direct if child and name in self.path(child)]
            whole = [sum(direct[child][at] for child in below) for at in (0, 1)]
            opening = [sum(early[child][at] for child in below) for at in (0, 1)]
            ceiling = clock(rule["ceiling"])
            handed = [self.in_force(child) for child, row in self.known_as.items() if row["parent"] == name]
            out[name] = {
                "charged": whole[0], "committed": whole[1], "remaining": None if ceiling is None else ceiling - sum(whole),
                "delegated": sum(clock(row["ceiling"]) or 0 for row in handed if row), "direct": tuple(direct[name]), "inPeriod": (whole[0] - opening[0], whole[1] - opening[1]),
                "toOfficer": {officer: sums for (up, officer), sums in fees.items() if up == name}}
        return out

    def alive(self, entry, lot, levels):
        ends = [(cell, amount) for move in entry.moves for cell, amount in ((move.source, -move.amount), (move.target, move.amount)) if entry.dim(cell, "lot") == lot]
        changes = defaultdict(int)
        for cell, amount in ends:
            if code(cell) in OWED_US + ("memo:claimed", "held:away") and not pledged(cell):
                changes[cell] += amount
                levels[lot, cell] += amount
        short = any(by < 0 for by in changes.values()) and any(level > 0 for (name, _), level in levels.items() if name == lot)
        outside = entry.evidence and any(move.basis in ("observed", "agreed", "unexplained") and code(move.source) != code(move.target) for move in entry.moves)
        return bool(ends and outside) and not short and not any(by > 0 for by in changes.values())

    def ended(self):
        out = defaultdict(int)
        for entry in (entry for entry in self.news if entry.evidence):
            changes = defaultdict(int)
            for move in (move for move in entry.moves if move.basis != "asserted"):
                source, target = move.source, move.target
                if awaited(source) and awaited(target) and kin(source) == kin(target):
                    continue
                for cell, other, amount in ((source, target, -move.amount), (target, source, move.amount)):
                    nothing = spot(other) == "outside" or code(other) == "asset:allowance" or spot(other) == "end" and end(code(other)) in ("lost", "wasted", "given", "unexplained")
                    changes[cell, "nothing" if nothing else "value"] += amount
            for (cell, what), amount in changes.items():
                out[cell, what, amount > 0] += abs(amount)
        return out

    def waiting(self):
        piles, given, repaid, signs, levels = defaultdict(Pile), defaultdict(int), [], defaultdict(int), defaultdict(int)
        idle, lots, self.paid = max(WEEK, self.idle()), {cell.lot for cell in self.cells if code(cell) in OWED_US} - {None}, []
        lent = lambda cell: code(cell) == "asset:lent" and cell.party
        real = lambda cell: about(cell).element in ("Asset", "Liability") and kin(cell) != "claims"
        for rank, entry in enumerate(self.entries):
            friends = set()
            for at, move in enumerate(entry.moves):
                purpose, left = entry.whose(move.source, move.target, "purpose"), move.amount
                ends = [(cell, sign if about(cell).element != "Liability" else -sign, other) for cell, other, sign in ((move.source, move.target, -1), (move.target, move.source, 1))]
                if all(map(awaited, (move.source, move.target))) and kin(move.source) == kin(move.target):
                    giver, taker = (move.source, move.target) if ends[0][1] < 0 else (move.target, move.source)
                    for old in piles[giver].take(min(left, piles[giver].held(1))):
                        left -= old.amount
                        given[old.first, taker] += old.amount if old.own and lent(taker) else 0
                        piles[taker].turn(1, old._replace(purpose=purpose or old.purpose, shown=max(old.shown, signs[giver.lot])))
                for cell, sign, other in ends:
                    if not left or not awaited(cell):
                        continue
                    gone = piles[cell].turn(sign, Piece(rank, purpose, left, at))
                    self.paid += [(cell, old, entry, move) for old in gone if sign < 0 and code(cell) in OWED_US and real(other)]
                    if lent(cell) and real(other):
                        friends.add(cell.party)
                        given[rank, cell] += left if sign > 0 else 0
                        repaid += [[entry.time, cell.party, max(signs[cell.lot], old.shown, self.entries[old.first].time), old] for old in gone if sign < 0]
            for friend in sorted(friends):
                self.renew(piles, given, repaid, friend, entry.time - idle)
            for lot in sorted(lots):
                signs[lot] = entry.time if self.alive(entry, lot, levels) else signs[lot]
        out, ended, self.piles = {}, self.ended(), piles
        for cell, pile in ((cell, pile) for cell, pile in piles.items() if about(cell).line in WAITS):
            grows = (about(cell).element == "Liability") == (pile.sign > 0)
            asks = code(cell) in OURS or about(cell).element != "Register" and not grows
            left, sums = ended[cell, "value", grows] + (0 if asks else ended[cell, "nothing", grows]), defaultdict(lambda: [0, None, 0])
            for piece in pile.pieces:
                part, row = min(left, piece.amount), sums[piece.purpose]
                row[:] = row[0] + pile.sign * piece.amount, row[1] if row[0] else self.entries[piece.first].time, row[2] + pile.sign * part
                left -= part
            for purpose, row in sums.items():
                out[purpose, about(cell).line, cell.lot, cell.party, cell.place, cell.unit] = tuple(row)
        return out

    def renew(self, piles, given, repaid, friend, since):
        for old in [row for row in repaid if row[1] == friend and row[0] >= since]:
            for (rank, cell), left in sorted(given.items(), key=lambda row: (row[0][0], row[0][1].lot or "")):
                if cell.party != friend or not self.entries[rank].time > old[2] or self.entries[rank].time < since:
                    continue
                pile, part = piles[cell], min(left, old[3].amount)
                for piece in [piece for piece in pile.pieces if piece.first == rank and piece.own and pile.sign > 0]:
                    less = min(part, piece.amount)
                    part, given[rank, cell], old[3] = part - less, given[rank, cell] - less, old[3]._replace(amount=old[3].amount - less)
                    pile.pieces.remove(piece)
                    pile.put(1, piece._replace(amount=piece.amount - less))
                    pile.put(1, piece._replace(amount=less, first=old[3].first, index=old[3].index, own=False, shown=piece.shown or max(old[3].shown, old[2] * (old[2] > self.entries[old[3].first].time))))

    def fleet(self):
        told, trips = defaultdict(list), [0, 0]
        for entry in self.entries:
            away, begun = {move.source.lot for move in entry.moves if code(move.source) == "held:service"}, [0, 0]
            for move in entry.moves:
                for cell, amount in ((move.source, -move.amount), (move.target, move.amount)):
                    what = "there" if code(cell) == "held:service" else "busy" if cell.account == "memo:open:busy" else "toil" if code(cell) in EFFORT and amount > 0 else None
                    if what and cell.lot:
                        told[cell.lot].append((entry.time, what, amount, cell, cell.lot in away))
                    begun = [begun[0] + amount * (cell.account == "memo:open:run"), begun[1] + amount * (what == "busy")]
            if self.inside(entry) and begun[0] > 0:
                trips = [trips[0] + begun[0], trips[1] + min(max(begun[1], 0), begun[0])]
        kinds, ships, worth, loose = set(), {}, defaultdict(int), 0
        for lot, events in told.items():
            units = busy = 0
            item = place = since = None
            for time, what, amount, cell, moved in events:
                if what == "there":
                    since = time if since is None or amount > 0 and units <= 0 and not moved else since
                    item, place = (item_of(cell.unit), cell.place) if amount > 0 or item is None else (item, place)
                    units += amount
                elif item is None:
                    continue
                busy += amount * (what == "busy")
                if what != "there" or amount > 0 and moved:
                    since = time
                    kinds.add(item)
            if units > 0:
                ships[lot] = item, place, since, busy
        for cell, amount in self.balances()[1].items():
            if spot(cell) == "plant":
                worth[cell.lot] += amount if cell.lot in ships else 0
                loose += 0 if cell.lot else amount
        rested = min(self.start + (self.stop - self.start) // 2, max(self.stop - self.idle() // 2, 0))
        parked = {lot: (item, place, worth[lot], since) for lot, (item, place, since, busy) in ships.items() if item in kinds and busy <= 0 and since <= rested}
        shelves, sums = defaultdict(int), defaultdict(lambda: [0, 0])
        for item, place, amount, _ in parked.values():
            shelves[item, place] += amount
        for item, place, amount, _ in parked.values():
            row = sums["cr" if shelves[item, place] > 0 else f"item:{item}"]
            row[0], row[1] = row[0] + (amount if shelves[item, place] > 0 else 1), row[1] + 1
        known = sum(worth[lot] for lot, row in ships.items() if row[0] in kinds)
        shown = {"trips": tuple(trips), "assets": (sum(worth[lot] for lot in ships) + loose, known)}
        return {"parked": parked, "idle": {unit: tuple(row) for unit, row in sums.items()}, "known": {what: row for what, row in shown.items() if any(row)}}

    def seen(self, entry):
        return [move for move in entry.moves if move.basis not in ("allocated", "estimated") and kind(move.target) != "paper"]

    def look(self, entry):
        entry = entry.plain or entry
        seen = self.seen(entry)
        if not seen:
            return entry.kind, entry.time, tuple(entry.at.items()), tuple(entry.moves)
        bare = lambda cell: cell._replace(purpose=None)
        return entry.kind, None, tuple(pair for pair in entry.at.items() if pair[0] != "purpose"), tuple(move._replace(source=bare(move.source), target=bare(move.target)) for move in seen)

    def turns(self, entry):
        out, seen = defaultdict(set), self.seen(entry)
        for at, move in enumerate(entry.moves):
            for side, cell in enumerate((move.source, move.target)) if move in seen else ():
                out[entry.given[at].root if at in entry.given else at, side] |= set(self.path(entry.dim(cell, "purpose")))
        return [out[key] for key in sorted(out)]

    def stirred(self, works):
        names = {name for name, row in works.items() if any(found[0] for found in row["lines"].values())}
        for move, entry in ((move, entry) for entry in filter(self.inside, self.entries) for move in entry.moves):
            names |= {entry.whose(move.source, move.target, "purpose")} | {cell.purpose for cell in (move.source, move.target) if cell.purpose}
        spent = {origin for origin, amount in self.added.items() if amount} | {origin for origin, way in self.ways() if way.end != "held"}
        names |= {origin.purpose for origin in spent if origin.unit == "cr"}
        return {up for name in names for up in (self.path(name) if name else [None])}

    def later(self):
        length, stretch, first = self.stop - self.start, max(self.stop - self.start, WEEK), min((entry.known for entry in self.said if entry.known is not None), default=None)
        prior = self.policy.get("prior")
        for chain, event in zip(self.chains, self.entries):
            turns, back = (max(self.start - event.time, 0) // max(1, span) for span in (length, stretch))
            end = self.start - turns * length
            cutoff = int(prior["knownByMs"]) if prior and not turns and int(prior["toMs"]) == end else end + self.known - self.stop
            if not self.inside(event) and back < 3 and end >= 0 and first <= cutoff:
                yield from ((entry, event.id, back) for entry in (chain if len(chain) > 1 else [event]) if entry.known > cutoff)

    def late(self, works):
        sums, seen = defaultdict(lambda: [0, 0, 0]), defaultdict(set)
        for entry, name, back in self.later():
            changes = defaultdict(int)
            for move in entry.moves:
                for cell, sign in ((move.source, 1), (move.target, -1)):
                    if about(cell).element in ("Revenue", "Expense"):
                        changes[entry.dim(cell, "purpose"), "cr"] += sign * move.amount
                    if code(cell) == "outcome:achieved" and entry.evidence and move.basis != "asserted":
                        changes[entry.dim(cell, "purpose"), unit(cell)] -= sign * move.amount
            for (purpose, what), amount in changes.items():
                for up in self.path(purpose) if purpose else [None]:
                    sums[up, what][back] += amount
                    seen[up] |= {name} if amount and not back else set()
        out, stirred, length = {}, self.stirred(works), self.stop - self.start
        for (name, what), parts in sums.items():
            alike = [part for part in parts if part * parts[0] > 0 and abs(part) * 10 >= abs(parts[0])]
            amount = nearest(abs(parts[0]), length, max(length, WEEK)) * (1 if parts[0] > 0 else -1)
            if len(alike) > 1 and amount and name in stirred:
                low, high = out.get(name, (0, 0, None))[:2]
                out[name] = (low + min(amount, 0), high + max(amount, 0), frozenset(seen[name])) if what == "cr" else (low, high, frozenset(seen[name]))
        return out

    def report(self):
        sources, ends = self.totals()
        works = self.works()
        begun, judged, older = self.spans()
        life, again, ever = self.to_date(judged, begun)
        strays = Astray(self, works, begun)
        return {
            "entries": sum(self.inside(entry) for entry in self.entries) + self.corrections, "corrections": self.corrections, "undated": self.undated,
            "sources": sources, "ends": ends, "nodes": self.nodes(), "edges": self.edges(), "origins": self.origins(),
            "purposes": {name: row for name, row in works.items()}, "whole": self.rolled(works), "pilots": self.pilots(), "cuts": self.cuts(), "authority": self.mandates(), "results": self.results(), "ties": self.owned.averages(), "watches": self.watches(),
            "waiting": self.waiting(), **self.fleet(), "toDate": life, "again": {**{(name, "period", what): found for (name, what), found in Again(self).found().items()}, **again}, "begun": begun, "older": {name: name in older for name in works}, "late": self.late(works),
            "astray": {**{(name, "period", what): found for (name, what), found in strays.found().items()}, **ever}, "friends": strays.friends}


class Owners(Twin):
    def __init__(self, twin):
        self.__dict__.update(twin.__dict__)
        self.numbers, self.pots = {name: at for at, name in enumerate([*self.ids, None])}, defaultdict(Pot)
        self.lot_of, self.queues, self.covered = self.beginners(), defaultdict(list), defaultdict(int)
        self.harm, self.explained = defaultdict(lambda: defaultdict(int)), {}
        self.shares, self.used, self.lacking = defaultdict(dict), [], defaultdict(dict)
        self.ties, self.purse, was = defaultdict(int), defaultdict(int), {}
        for entry in self.entries:
            self.apply(entry)
            for move in entry.moves:
                self.purse[move.source] -= move.amount
                self.purse[move.target] += move.amount
            now = self.stands()
            for owner in {**was, **now}:
                self.ties[owner] += (now.get(owner, 0) - was.get(owner, 0)) * (self.stop - max(self.start, entry.time))
            was = now

    def stands(self):
        out = defaultdict(int)
        for tank, pot in self.pots.items():
            if tank.unit == "cr" and tank.spot in ("stock", "job", "plant", "right"):
                out[None] -= pot.hole
                for owner, amount in pot.parts.items():
                    out[owner] += amount
        claims, cover = defaultdict(int), defaultdict(int)
        for cell, amount in self.purse.items():
            if code(cell) == "asset:restricted":
                out[self.lot_of.get(cell.lot)] += amount
            if code(cell) in OWED_US:
                claims[cell.lot, cell.party] += amount
            if code(cell) == "asset:allowance":
                cover[cell.lot, cell.party] -= amount
        for lot, party in claims.keys() | cover.keys():
            first, rows, left = self.lot_of.get(lot), self.queues[lot, party], max(0, cover[lot, party])
            out[first] += claims[lot, party] - cover[lot, party] - sum(row[1] for row in rows) + left
            for owner, amount, _ in rows:
                part = min(left, amount)
                left -= part
                out[first or owner] += amount - part
            out[first] -= left
        return out

    def averages(self):
        length, whole = max(1, self.stop - self.start), defaultdict(int)
        for name in self.numbers:
            for up in self.path(name) if name else [None]:
                whole[up] += self.ties[name]
        rounded = lambda amount: nearest(abs(amount), 1, length) * (1 if amount > 0 else -1)
        return {**{(name, "own"): rounded(self.ties[name]) for name in self.numbers}, **{(name, "whole"): rounded(whole[name]) for name in self.numbers}}

    def shared(self):
        order = lambda row: self.numbers[row[0]]
        return [entry.shared({at: sorted(parts.items(), key=order) for at, parts in self.shares[entry.id].items()}) if entry.id in self.shares else entry for entry in self.entries]

    def beginners(self):
        out = {}
        for entry in self.entries:
            if all(about(move.target).element in ("Time", "Operator", "Outcome") for move in entry.moves):
                continue
            for move in entry.moves:
                for lot in (move.target.lot, move.source.lot, entry.at["lot"]):
                    if lot:
                        out.setdefault(lot, entry.whose(move.source, move.target, "purpose"))
        return out

    def buyer(self, entry, move):
        lots = (self.lot_of.get(lot) for lot in (move.target.lot, move.source.lot, entry.at["lot"]))
        return entry.whose(move.source, move.target, "purpose") or next(filter(None, lots), None)

    def keeps(self, parts, amount):
        held = min(amount, sum(parts.values()))
        return filled(merge(share(held, parts, self.numbers.__getitem__) if held else {}, {None: amount - held}))

    def begin(self, entry):
        self.fixed, self.debts = {}, {}
        for at, move in enumerate(entry.moves):
            debts = self.settle_claims(entry, at)
            if debts is not None:
                side = move.source if code(move.source) in OWED_US + ("asset:allowance",) else move.target
                first = self.lot_of.get(side.lot)
                self.debts[at] = [(first or owner, amount, root) for owner, amount, root in debts]
                self.fixed[at] = merge(*({owner: amount} for owner, amount, _ in self.debts[at]))
        for at, move in enumerate(entry.moves):
            for cell, other, sign in ((move.target, move.source, 1), (move.source, move.target, -1)):
                if spoiled(cell):
                    for owner, amount in self.bearers(entry, at, cell, other).items():
                        for name, what in (("lot", entry.near(cell, other, "lot")), ("item", entry.what(cell, other))):
                            if what:
                                self.harm[unit(move.target), name, what][owner] += sign * amount
        self.come_back(entry)

    def settle_claims(self, entry, at):
        move = entry.moves[at]
        source, target, left, gone = move.source, move.target, move.amount, None
        if code(source) in OWED_US:
            queue, gone = self.queues[source.lot, source.party], []
            while left and queue:
                owner, amount, root = queue[0]
                part = min(amount, left)
                left -= part
                gone.append((owner, part, root))
                queue[:1] = [(owner, amount - part, root)] if amount > part else []
            gone += [(None, left, (entry.id, at))] * (left > 0)
        if code(target) in OWED_US:
            self.queues[target.lot, target.party] += gone if gone is not None else [(self.buyer(entry, move), move.amount, (entry.id, at))]
            self.covered[source.lot, source.party] += move.amount * (code(source) == "asset:allowance")
        elif code(source) == "asset:allowance":
            past, gone = self.covered[source.lot, source.party], []
            for owner, amount, root in self.queues[source.lot, source.party]:
                skipped = min(past, amount)
                part = min(amount - skipped, left)
                past, left = past - skipped, left - part
                gone += [(owner, part, root)] * (part > 0)
            gone += [(None, left, (entry.id, at))] * (left > 0)
            self.covered[source.lot, source.party] += move.amount
        if code(target) == "asset:allowance":
            self.covered[target.lot, target.party] = max(0, self.covered[target.lot, target.party] - move.amount)
        return gone

    def bearers(self, entry, at, cell, other):
        amount, tank = entry.moves[at].amount, self.tank(other)
        named = entry.dim(cell, "purpose")
        if named:
            return {named: amount}
        if at in self.fixed:
            return self.fixed[at]
        cause = self.explained.get(entry.moves[at].clears)
        if cause is not None:
            return self.keeps(cause, amount)
        return self.keeps(dict(self.pots[tank].parts), amount) if tank else {self.lot_of.get(other.lot): amount}

    def come_back(self, entry):
        weights = {}
        for at, move in enumerate(entry.moves):
            cell, other = (move.source, move.target) if code(move.source) == "revenue:recovery" else (move.target, move.source)
            if code(cell) != "revenue:recovery" or entry.dim(cell, "purpose"):
                continue
            item = entry.what(cell, other)
            for key in (("lot", entry.near(cell, other, "lot")), ("item", item)):
                harmed = {owner: amount for owner, amount in self.harm[(unit(move.target), *key)].items() if amount > 0} if key[1] else {}
                if harmed:
                    weights.setdefault(f"item:{item}", harmed)
                    self.hand(entry, at, share(move.amount, harmed, self.numbers.__getitem__))
                    break
        for at, move in enumerate(entry.moves):
            if about(move.source).element == "In" and spot(move.target) == "goods" and unit(move.target) in weights and not entry.whose(move.source, move.target, "purpose"):
                self.hand(entry, at, share(move.amount, weights[unit(move.target)], self.numbers.__getitem__))

    def hand(self, entry, at, parts):
        self.fixed[at] = parts
        if any(parts):
            self.shares[entry.id][at] = parts

    def step(self, entry, at):
        move = entry.moves[at]
        source, target = self.tank(move.source), self.tank(move.target)
        if source == target:
            return
        order, amount = self.numbers.__getitem__, move.amount
        if source is None:
            payer = self.lot_of.get(move.source.lot) if spoiled(move.target) else self.buyer(entry, move)
            parts = self.fixed.get(at) or {payer: amount}
        else:
            pot = self.pots[source]
            held, payer = min(pot.total, amount), self.buyer(entry, move)
            own = pot.lose({payer: min(held, pot.parts[payer])}) if target is None and pot.parts.get(payer) and held else {}
            left = held - sum(own.values())
            parts = merge(own, pot.lose(share(left, dict(pot.parts), order)) if left else {})
            if amount > held:
                pot.hole += amount - held
                first = self.lot_of.get(move.source.lot) if spot(move.source) in ("job", "plant", "right") else None
                parts[entry.whose(move.source, move.target, "purpose") or first] += amount - held
        cause = self.explained.get(move.clears)
        parts = self.keeps(cause, amount) if cause is not None else filled(parts)
        self.tell(entry, at, source, target, parts)
        if target is not None:
            pot, taker = self.pots[target], self.taker(entry, move)
            parts = {taker: amount} if taker else parts
            size = min(pot.hole, amount)
            pot.hole -= size
            into = share(size, parts, order) if size else {}
            for owner, part in parts.items():
                if part > into.get(owner, 0):
                    pot.parts[owner] += part - into.get(owner, 0)

    def taker(self, entry, move):
        named = entry.whose(move.source, move.target, "purpose")
        if spot(move.target) in ("job", "plant", "right") or code(move.target) in ("held:job", "held:service"):
            return self.lot_of.get(move.target.lot) or named
        return named if (spot(move.source), spot(move.target)) == ("stock", "stock") and move.source.item != move.target.item else None

    def tell(self, entry, at, source, target, parts):
        move, missing = entry.moves[at], ("equity:unidentified", "out:missing")
        ended, returns = target is not None and target.spot == "end", source is not None and source.spot == "end"
        if ended and code(move.target) in missing:
            if entry.versions == 1:
                self.explained[f"{entry.id}:{at}"] = parts
            if kind(move.target) == "money":
                self.lacking[entry.id, move.target] = merge(self.lacking[entry.id, move.target], parts)
            return
        if not ended and (not returns or code(move.source) in missing):
            return
        cell, sign = (move.target, 1) if ended else (move.source, -1)
        purpose = entry.dim(cell, "purpose")
        if spoiled(cell) and not purpose:
            self.hand(entry, at, parts)
            return
        paid = ended and source is None and at not in self.debts
        named = purpose and not spoiled(cell) and code(cell) != "expense:shrinkage"
        if paid or named or feeds(cell) or not any(owner and owner != purpose for owner in parts):
            return
        for owner, amount, root in self.debts.get(at) or [(owner, amount, None) for owner, amount in parts.items()]:
            self.used.append((entry.id, at, cell, owner, sign * amount, root if root != (entry.id, at) else None))


class Divided(Twin):
    def __init__(self, twin):
        self.__dict__.update(twin.__dict__)
        self.pots, self.places = defaultdict(Pot), {"own": 0, **{("shared", name): at + 1 for at, name in enumerate([None, *self.ids])}}
        self.roots = {entry.id: self.divides(entry) for entry in self.entries}
        before = None
        for entry in self.entries:
            before = self.spread() if before is None and self.inside(entry) else before
            self.apply(entry)
        self.early = self.spread() if before is None else before

    def spread(self):
        return merge(*({(tank.purpose, key[1]): amount for key, amount in pot.parts.items() if key != "own"} for tank, pot in self.pots.items() if tank.spot == "end" and CHART[tank.code].element == "Expense"))

    def ended(self):
        return filled(merge(self.spread(), {key: -amount for key, amount in self.early.items()}))

    def tank(self, cell):
        return super().tank(cell) if kind(cell) == "money" else None

    def begin(self, entry):
        pass

    def taker(self, entry, move):
        joins = spot(move.target) in ("job", "plant", "right")
        return joins and self.owned.lot_of.get(move.target.lot) or entry.whose(move.source, move.target, "purpose")

    def bought(self, entry, move):
        same = lambda cell: unit(cell) == f"item:{move.target.item}" and (cell.place, cell.lot) == (move.target.place, move.target.lot)
        return spot(move.target) in ("stock", "plant") and any(kind(goods.target) == "goods" and spot(goods.source) == "outside" and same(goods.target) for goods in entry.moves)

    def measured(self, entry, move):
        item, who = entry.dim(move.source, "item") or entry.dim(move.target, "item"), self.taker(entry, move)
        near = [goods for goods in entry.moves if kind(goods.target) == "goods" and unit(goods.target) == f"item:{item}"]
        return any(who in (self.taker(entry, goods), self.owned.lot_of.get(entry.dim(goods.target, "lot")) or 0) for goods in near)

    def divides(self, entry):
        groups, out = defaultdict(list), {}
        for at, move in enumerate(entry.moves):
            back = (spot(move.source), spot(move.target)) == ("end", "purse")
            purse, cell = (move.target, move.source) if back else (move.source, move.target)
            if at in entry.given or kind(move.target) != "money" or spot(cell) in ("purse", "outside") or code(move.source) == "equity:opening" or self.bought(entry, move):
                continue
            groups[purse, back, "work" if spot(cell) != "end" or code(cell) == "expense:idle" else cell._replace(purpose=None)].append(at)
        for purse, back in {key[:2] for key in groups}:
            costs = [key for key in groups if key[:2] == (purse, back) and key[2] != "work"]
            if len(costs) == 1 and (purse, back, "work") in groups:
                groups[costs[0]] = sorted(groups[costs[0]] + groups.pop((purse, back, "work")))
        for turns in groups.values():
            giver, names = entry.moves[turns[0]].source, {self.taker(entry, entry.moves[at]) for at in turns}
            keeps = sum(((move.target == giver) - (move.source == giver)) * move.amount for move in entry.moves)
            names |= {giver.purpose} if spot(giver) == "end" and MARKS["purpose"] in about(giver).takes and keeps else set()
            if len(names) < 2 or all(self.measured(entry, entry.moves[at]) for at in turns):
                continue
            paths = [self.path(name) if name else [] for name in names]
            out.update(dict.fromkeys(turns, ("shared", next((up for up in paths[0] if all(up in path for path in paths)), None))))
        return out

    def step(self, entry, at):
        move, order = entry.moves[at], self.places.__getitem__
        source, target, name = self.tank(move.source), self.tank(move.target), self.roots[entry.id].get(at, "own")
        if source == target:
            return
        parts = {"own": move.amount}
        if source is not None:
            pot = self.pots[source]
            held = min(pot.total, move.amount)
            first = pot.lose({name: min(held, pot.parts[name])}) if target is None and held and pot.parts.get(name) else {}
            left = held - sum(first.values())
            parts = merge(first, pot.lose(share(left, dict(pot.parts), order)) if left else {}, {"own": move.amount - held})
            pot.hole += move.amount - held
        if target is not None:
            parts, pot = {name: move.amount} if name != "own" else filled(parts), self.pots[target]
            size = min(pot.hole, move.amount)
            into = share(size, parts, order) if size else {}
            pot.hole -= size
            for key, part in parts.items():
                if part > into.get(key, 0):
                    pot.parts[key] += part - into.get(key, 0)


class Return(NamedTuple):
    sold: int
    back: int
    undone: Entry
    gains: Counter
    pool: tuple
    cost: int


class Again:
    def __init__(self, twin):
        self.twin, self.out, self.unsaid = twin, defaultdict(lambda: (0, 0)), set()
        self.trusted = {row["id"] for row in twin.policy["parties"] if row["kind"] == "independent"}
        self.first, self.open = sum(entry.time <= twin.start for entry in twin.entries), set()
        self.returns, self.forths = self.returned(), self.sent()
        before = [entry for entry in twin.loose if any(time is not None and time <= twin.start for time in (entry.time, entry.known))]
        groups, later, masks = self.groups([] if twin.ever else before), set(), {}
        for group in groups:
            ways = [twin.turns(entry) for entry in group]
            masks[group[0].id] = {up for turns in ways for way in turns for up in way if len({tuple(up in other for other in patterns) for patterns in ways}) > 1}
            later |= {entry.id for entry in group[1:]}
        self.later = later
        for at, (chain, entry) in enumerate(zip(twin.chains, twin.entries)):
            inside, mask, versions = twin.inside(entry), masks.get(entry.id, set()), self.versions(chain, entry)
            whole = lambda: summed(self.without(entry.moves, entry) if inside else {}, self.linked(at))
            self.open |= {entry.id} if entry.id in later or versions or not entry.evidence else set()
            if entry.id in later:
                self.tell("same-receipt", [summed(whole(), self.costs(self.gone(at), (at, entry.moves)))], [entry, *self.tied(at)], lambda up: True)
                continue
            if mask and inside:
                self.tell("same-receipt", [whole()], [entry, *self.tied(at)], lambda up: up in mask)
            ways = [summed(self.without(old.moves, old) if inside else {}, self.costs([(at + 1, old.moves, -1)], (at, old.moves))) for old in versions]
            loose = [move for move in entry.moves if not entry.evidence or move.basis == "asserted"]
            if not versions and not entry.evidence:
                ways = [summed(whole(), self.costs(self.gone(at), (at, entry.moves)))]
            elif not versions and loose:
                ways = [summed(self.without(loose, entry) if inside else {}, self.costs([(at + 1, loose, -1)], (at, loose)))]
            self.tell("no-evidence", ways, [entry, *versions, *self.tied(at)], lambda up: up not in mask)
        for entry in twin.loose:
            effect = {} if entry in before and not twin.ever else {name: -amount for name, amount in self.without(entry.moves, entry).items()}
            self.tell("no-time", [summed(effect, self.costs([(self.first, entry.moves, 1)]))], [entry], lambda up: True)
        self.owing()

    def found(self):
        return {key: ends for key, ends in self.out.items() if any(ends)} | {key: UNSAID for key in self.unsaid}

    def tell(self, what, ways, entries, counts):
        ways = [summed(*({up: amount} for name, amount in way.items() for up in self.twin.path(name))) for way in ways]
        cells = [(entry, cell) for entry in entries for move in entry.moves for cell in (move.source, move.target)]
        sales = [(entry, *(price(entry, move) or ())) for entry in entries for move in entry.moves]
        blurred = any(code(cell) in OWED_US for _, cell in cells) or any(row[1:] and row[0].dealer(row[1]) not in self.trusted for row in sales)
        for up in {up for way in ways for up in way if counts(up)}:
            low, high = self.out[up, what]
            self.out[up, what] = low + min(0, *(way[up] for way in ways)), high + max(0, *(way[up] for way in ways))
        near = {up for way in ways for up in way} | {up for entry, cell in cells for up in self.twin.path(entry.dim(cell, "purpose"))}
        self.unsaid |= {(up, what) for up in near} if blurred and ways else set()

    def owing(self):
        twin, debts = self.twin, self.debts()
        twin.waiting()
        kinds, ended = {row["id"]: row["kind"] for row in twin.policy["parties"]}, twin.ended()
        covered = {(cell.lot, cell.party) for cell in twin.cells if code(cell) == "asset:allowance"}
        half = twin.idle() // 2
        rows = [(cell, piece, max(twin.stop - twin.entries[old.first].time for old in pile.pieces)) for cell, pile in twin.piles.items() if code(cell) in OWED_US and pile.sign > 0 for piece in pile.pieces]
        rows += [(cell, piece, twin.stop - twin.entries[piece.first].time) for cell, piece, entry, move in twin.paid if not entry.evidence or move.basis == "asserted" or entry.id in self.later]
        raised = Counter((piece.first, piece.index) for _, piece, _ in rows)
        for cell, piece, age in rows:
            entry = twin.entries[piece.first]
            source, sale = about(entry.moves[piece.index].source).element, price(entry, entry.moves[piece.index])
            if kinds.get(cell.party, "unknown") not in ("related", "unknown") or not twin.inside(entry) or sale and sale[1] > 0 or source in ("Revenue", "Expense") and entry.id in self.open:
                continue
            settled = any(ended[cell, what, grows] for what in ("value", "nothing") for grows in (True, False))
            vague = settled or (cell.lot, cell.party) in covered or age > half or raised[piece.first, piece.index] > 1
            lost = {"Liability": min(piece.amount, debts[piece.first, piece.index]), "Equity": 0}.get(source, piece.amount)
            for up in twin.path(piece.purpose):
                self.out[up, "friend-owes"] = self.out[up, "friend-owes"][0] - lost, 0
                self.unsaid |= {(up, "friend-owes")} if vague else set()

    def debts(self):
        queues, out = defaultdict(list), Counter()
        for rank, entry in enumerate(self.twin.entries):
            for at, move in enumerate(entry.moves):
                left = move.amount
                while left and queues[move.target]:
                    raised, open_ = queues[move.target].pop(0)
                    part = min(left, open_)
                    left -= part
                    out[raised] += part * (about(move.source).element in ("Asset", "Revenue", "Expense") and code(move.source) not in CLAIMS)
                    queues[move.target][:0] = [(raised, open_ - part)] * (open_ > part)
                if about(move.source).element == "Liability":
                    queues[move.source].append(((rank, at), move.amount))
        return out

    def groups(self, before):
        rows = before + self.twin.entries
        told = Counter(receipt for entry in rows for receipt in entry.evidence)
        groups = []
        for at, entry in enumerate(rows):
            shown = {receipt for receipt in entry.evidence if told[receipt] > 1}
            near = [group for group in groups if any(shown & set(rows[other].evidence) and self.twin.look(rows[other]) == self.twin.look(entry) for other in group)] if shown else []
            groups = [group for group in groups if group not in near] + [[at, *(other for group in near for other in group)]] if shown else groups
        return [[rows[at] for at in sorted(group)] for group in groups if len(group) > 1]

    def versions(self, chain, entry):
        return [self.dealt(chain[start:], entry) for start in stops(chain)]

    def dealt(self, changes, entry):
        old = copy(fold(changes))
        if entry.given:
            moves, old.moves = old.moves, []
            for move in moves:
                parts = Counter()
                for at, given in entry.given.items():
                    root = entry.plain.moves[given.root]
                    if {(move.source, move.target), (move.target, move.source)} & {(root.source, root.target)}:
                        parts[given.purpose] += entry.moves[at].amount
                order = sorted(parts, key=lambda name: (name is None, name or ""))
                for name, amount in zip(order, split(move.amount, [parts[name] for name in order])) if order else ():
                    old.moves += [move._replace(amount=amount, source=owned(move.source, name), target=owned(move.target, name))] * (amount > 0)
                old.moves += [] if order else [move]
        return old

    def without(self, moves, entry):
        out = Counter()
        for move in moves:
            for cell, sign in ((move.source, -1), (move.target, 1)):
                if about(cell).element in ("Revenue", "Expense"):
                    out[entry.dim(cell, "purpose")] += sign * move.amount
        return out

    def returned(self):
        chains, out, sums = self.twin.chains, [], defaultdict(list)
        place = {entry.id: at for at, chain in enumerate(chains) for entry in chain}
        for at, chain in enumerate(chains):
            for undone in chain:
                cause = place.get(undone.evidence[0] if undone.evidence else None, at)
                if undone.revision > 1 and re.search(r"/r\d+$", undone.id) and self.twin.seen(undone) and cause != at:
                    sums[cause].append((at, undone))
        for back, rows in sums.items():
            entry, amounts = self.twin.entries[back], Counter()
            kept = [{move.target.lot: move.amount for move in undone.moves if code(move.target) == "held:away" and kind(move.target) == "goods"} for _, undone in rows]
            units = [sum(move.amount for move in undone.moves if code(move.target) == "held:away" and kind(move.target) == "goods") for _, undone in rows]
            for move in entry.moves:
                if (code(move.source), code(move.target)) == ("revenue:gain", "liability:borrowed"):
                    amounts["more", entry.dim(move.source, "purpose")] += move.amount
                if code(move.target) == "expense:other":
                    amounts["less", entry.dim(move.target, "purpose")] += move.amount
                if (code(move.source), code(move.target)) == ("equity:contributed", "liability:borrowed"):
                    amounts["given", None] += move.amount
            for turn, (sold, undone) in enumerate(rows):
                part = lambda key: split(amounts[key], units)[turn] if sum(units) else 0
                gains = Counter({name: part(("more", name)) - part(("less", name)) for _, name in amounts})
                homes = [move for move in entry.moves if spot(move.source) == "stock" and move.source.lot in kept[turn] and not (spot(move.target) == "stock" and move.target.lot in kept[turn])]
                owed = sum(move.amount for move in undone.moves if code(move.source) == "liability:borrowed")
                cost = owed - sum(gains.values()) - part(("given", None)) - sum(move.amount for move in homes)
                out.append(Return(sold, back, undone, gains, self.twin.pool(homes[0].target) if homes else None, cost if homes else 0))
        return out

    def sent(self):
        out, twin = defaultdict(list), self.twin
        for at, entry in enumerate(twin.entries):
            found = defaultdict(list)
            for turn, move in enumerate(entry.moves):
                for hand in twin.hands.get((entry.id, turn), ()):
                    found[twin.pool(move.source)].append((hand.of, unit(move.target), hand.units, hand.came))
            for pool, rows in found.items():
                fixed = sum(move.amount for move in entry.moves if settled(entry, move, twin.pool) and twin.pool(move.source) == pool)
                units = sum(move.amount for move in entry.moves if goes(move) and twin.pool(move.source) == pool)
                more = max(0, fixed - sum(row[3] for row in rows)) if units > sum(row[2] for row in rows) else 0
                weights = [row[3] for row in rows] + [more]
                money = sum(move.amount for move in entry.moves if kind(move.target) == "money" and twin.pool(move.source) == pool != twin.pool(move.target))
                for row, cost in zip(rows, split(fixed or min(money, sum(weights)), weights) if sum(weights) else [0] * len(rows)):
                    out[at, pool].append((*row, cost))
        return out

    def swapped(self, at, key, root):
        units = cost = stood = 0
        for of, what, part, came, booked in self.forths.get((at, key), ()) if root else ():
            if of != root[0]:
                continue
            (all_, price), (less, cheaper) = bought(self.twin.entries[of].moves, what), bought(root[1], what)
            kept, dear = max(0, all_ - less), max(0, price - cheaper)
            back = min(kept, part)
            units += part - back
            cost += came - (nearest(dear, back, kept) if back else 0)
            stood += nearest(booked, part - back, part)
        return units, cost, stood

    def tied(self, at):
        return [entry for row in self.returns if at in (row.sold, row.back) for entry in (row.undone, self.twin.entries[row.sold], self.twin.entries[row.back])]

    def linked(self, at):
        out, entries = Counter(), self.twin.entries
        for row in self.returns:
            if row.back == at and self.twin.inside(entries[row.sold]):
                out.update(self.without(row.undone.moves, row.undone))
            if row.sold == at and self.twin.inside(entries[row.back]):
                out.subtract(row.gains)
        return out

    def gone(self, at):
        rows = [(at + 1, self.twin.entries[at].moves, -1)]
        rows += [(row.sold + 1, row.undone.moves, -1) for row in self.returns if row.back == at]
        return rows + [(row.back + 1, {row.pool: row.cost}, 1) for row in self.returns if row.sold == at and row.pool]

    def differs(self, changes, sign):
        pools, jobs = defaultdict(Counter), Counter()
        if isinstance(changes, dict):
            return {key: Counter(cost=cost) for key, cost in changes.items()}, jobs
        for move in changes:
            what = {"money": "cost", "goods": "units"}.get(kind(move.target))
            for cell, way in ((move.source, -sign), (move.target, sign)) if what else ():
                if self.twin.pool(cell):
                    pools[self.twin.pool(cell)][what] += way * move.amount
                if spot(cell) == "job" and what == "cost":
                    jobs["job", cell.lot] += way * move.amount
        return pools, jobs

    def costs(self, changes, root=None):
        booked, works, more, owing, out = defaultdict(Counter), Counter(), defaultdict(Counter), Counter(), Counter()
        for at, entry in enumerate(self.twin.entries):
            for start, moves, sign in changes:
                if start == at:
                    pools, jobs = self.differs(moves, sign)
                    owing.update(jobs)
                    for key, amounts in pools.items():
                        more[key].update(amounts)
            self.moved(at, entry, booked, works, more, owing, out, root)
        return out

    def moved(self, at, entry, booked, works, more, owing, out, root):
        leaves, comes, fed, left, later = defaultdict(list), defaultdict(Counter), Counter(), defaultdict(list), []
        for move in entry.moves:
            what, source, target = {"money": "cost", "goods": "units"}.get(kind(move.target)), self.twin.pool(move.source), self.twin.pool(move.target)
            if not what or source and source == target:
                continue
            if source:
                leaves[source].append(("sent" if goes(move) else "fixed" if settled(entry, move, self.twin.pool) else what, move.target, move.amount))
            if target:
                comes[target][what] += move.amount
            jobs = [("job", cell.lot) if spot(cell) == "job" else None for cell in (move.source, move.target)]
            if what == "cost" and jobs[0] != jobs[1]:
                fed[jobs[1]] += move.amount
                left[jobs[0]].append((move.target, move.amount))

        def lands(amount, parts):
            for (cell, _), part in zip(parts, split(abs(amount), [size for _, size in parts])) if amount else ():
                part = part if amount > 0 else -part
                if self.twin.pool(cell):
                    later.append((self.twin.pool(cell), part))
                elif spot(cell) == "job" or code(cell) == "out:spent":
                    owing["job", cell.lot] += part
                elif about(cell).element in ("Expense", "Out", "In") and code(cell) != "out:missing" and self.twin.inside(entry):
                    out[entry.dim(cell, "purpose")] -= part

        for key, rows in leaves.items():
            units = sum(amount for what, _, amount in rows if what == "units")
            sent, fixed = (sum(amount for what, _, amount in rows if what == word) for word in ("sent", "fixed"))
            money = [(cell, amount) for what, cell, amount in rows if what == "cost"]
            paid, away = sum(amount for _, amount in money), [(cell, amount) for what, cell, amount in rows if what == "sent"]
            money = [(cell, amount) for cell, amount in money if spot(cell) != "purse"]
            homes = [(cell, amount) for what, cell, amount in rows if what == "fixed" and spot(cell) != "purse"]
            if sent and paid and not fixed:
                fixed, homes = sum(row[4] for row in self.forths.get((at, key), ())), money
                paid -= fixed
            elif sent:
                cash = sum(amount for what, cell, amount in rows if what == "fixed" and spot(cell) == "purse")
                homes = homes + [(cell, part) for (cell, _), part in zip(away, split(cash, [amount for _, amount in away])) if part]

            def gives(state, back, price):
                if back <= 0:
                    return price
                if state["units"] < back:
                    return state["cost"] + nearest(fixed, back - state["units"], sent)
                return state["cost"] if state["units"] == back or state["cost"] < price else price

            def leaving(state, sold=(0, 0, 0)):
                goes_ = gives(state, sent - sold[0], price - sold[1]) if follows else fixed - sold[2]
                left = {"units": max(0, state["units"] - sent + sold[0]), "cost": max(0, state["cost"] - goes_)}
                wanted = units + sold[0]
                average = nearest(left["cost"], wanted, left["units"]) if 0 < wanted <= left["units"] else left["cost"] if wanted and left["units"] else 0
                short = max(0, wanted - left["units"])
                whole = average + (nearest(paid + sold[2], short, wanted) if short else 0)
                own = nearest(whole, units, wanted) if sold[0] else whole
                return own, goes_ + whole - own, {"units": max(0, left["units"] - wanted), "cost": left["cost"] - average}

            here, known = booked[key], self.forths.get((at, key), ())
            price = sum(row[3] for row in known) if sent else fixed
            price = max(price, fixed) if sent > sum(row[2] for row in known) else price
            follows = gives(here, sent, price) == fixed
            other = {what: max(0, here[what] + more[key][what]) for what in ("units", "cost")}
            (shown, went, rest), (else_, goes_back, stays) = leaving(here), leaving(other, self.swapped(at, key, root))
            more[key] = Counter({what: stays[what] - rest[what] for what in rest})
            lands(else_ - shown, money or [(cell, amount) for what, cell, amount in rows if what == "units"])
            lands(goes_back - went, homes or away)
            booked[key] = Counter(units=rest["units"], cost=max(0, here["cost"] - paid - fixed))
        works.update({job: amount for job, amount in fed.items() if job})
        for job, parts in left.items():
            if job:
                gone, held, owes = sum(amount for _, amount in parts), works[job], owing.pop(job, 0)
                part = owes if gone >= held else nearest(abs(owes), gone, held) * (1 if owes > 0 else -1)
                owing[job] += owes - part
                lands(part, parts)
                works[job] = max(0, held - gone)
        for key, amounts in comes.items():
            booked[key].update(amounts)
        for key, part in later:
            more[key]["cost"] += part


class Heap(NamedTuple):
    result: int = 0
    sales: int = 0
    risky: int = 0
    maybe: int = 0
    units: Counter = Counter()
    results: Counter = Counter()

    def plus(self, other):
        return Heap(self.result + other.result, self.sales + other.sales, self.risky + other.risky, self.maybe + other.maybe, summed(self.units, other.units), summed(self.results, other.results))


class Astray:
    def __init__(self, twin, works, begun):
        self.twin, self.begun, self.rolled = twin, self.starts(twin, begun), twin.rolled(works)
        before = lambda entry: any(time is not None and time <= twin.start for time in (entry.time, entry.known))
        self.dated = [entry for entry in twin.entries if twin.inside(entry)]
        self.looked = self.dated + [entry for entry in twin.loose if not before(entry)]
        self.event = {entry.id: event for chain, event in zip(twin.chains, twin.entries) for entry in chain}
        self.named = {entry.id: entry for entry in twin.entries}
        self.kinds = {row["id"]: row["kind"] for row in twin.policy["parties"]}
        self.friends = any(move.source.account in ("in:bought", "in:given") and self.risky(entry.whose(move.source, move.target, "party")) for entry in twin.entries for move in entry.moves)
        self.taken, self.out, self.vague = defaultdict(int), defaultdict(lambda: [0, 0, set()]), defaultdict(int)
        self.crews = self.crewed()
        twin.waiting()
        self.settled = Counter()
        for _, piece, _, _ in twin.paid:
            self.settled[twin.entries[piece.first].id, piece.index] += piece.amount
        self.missing()
        self.elsewhere()
        for entry in self.looked:
            self.nameless(entry)

    def found(self):
        for name in self.vague:
            self.out[name, "no-purpose"]
        ends = lambda key, low: UNSAID if self.friends else (low - self.vague[key[0]], low) if low is not None and key[1] == "no-purpose" and key[0] in self.vague else low
        return {key: (ends(key, low), high, frozenset(entries)) for key, (low, high, entries) in self.out.items() if low or high or low is None or isinstance(ends(key, low), tuple)}

    def starts(self, twin, begun):
        out = dict(begun)
        for row in twin.policy["purposes"]:
            approval = min(row["revisions"], key=lambda one: int(one["revision"]), default=None)
            for up in twin.path(row["id"]) if approval and int(approval["admittedMs"]) <= twin.known else ():
                if out.get(up) is not None:
                    out[up] = min(out[up], int(approval["effectiveMs"]))
        return out

    def term(self, entry):
        return 0 if None in (entry.time, entry.known) else self.twin.term(entry)

    def crewed(self):
        out = defaultdict(set)
        for entry in self.looked:
            for at, move in enumerate(entry.moves):
                names = {entry.whose(move.source, move.target, "purpose"), move.source.purpose, move.target.purpose} - {None}
                who = None if at in entry.given else self.twin.doer(entry, move, entry.whose(move.source, move.target, "actor"))
                if who:
                    out[self.term(entry), who] |= {up for name in names for up in self.twin.path(name)}
        return out

    def team(self, entry, who):
        later = lambda name: self.twin.known_as.get(name, {}).get("level") in ("order", "project") and None not in (entry.time, self.begun.get(name)) and self.begun[name] > entry.time
        return {name for name in self.crews[self.term(entry), who] if not later(name)} if who else set()

    def risky(self, party):
        return self.kinds.get(party, "unknown") in ("unknown", "self", "member", "related")

    def add(self, names, what, low, high, entries):
        for name in names:
            row = self.out[name, what]
            row[:] = None if None in (low, row[0]) else row[0] + low, row[1] + high, row[2] | set(entries)

    def asks(self, item):
        return self.twin.asked(item, self.twin.stop)

    def cost(self, name, units):
        total = 0
        for unit_, amount in units.items():
            skip, left = max(self.rolled.get(name, {}).get(("unpriced", unit_), 0), 0) + self.taken[name, unit_], max(amount, 0)
            for price, depth in self.asks(item_of(unit_)) if left else ():
                passed = min(skip, depth)
                part = min(depth - passed, left)
                skip, left, total = skip - passed, left - part, total + part * price
            if left:
                return None
        return total

    def take(self, name, units):
        for unit_, amount in units.items():
            self.taken[name, unit_] += max(amount, 0)

    def settle(self, what, burdens):
        for name, rows in burdens.items():
            units = summed(*(Counter({unit_: amount}) for _, unit_, amount in rows))
            cost = self.cost(name, units)
            if cost != 0:
                self.take(name, units)
                self.add([name], what, None if cost is None else -cost, 0, {entry for entry, _, _ in rows})

    def missing(self):
        for outward, _, left, entry, move in self.twin.roots():
            event = self.event[entry.id]
            if not left or not self.twin.inside(event):
                continue
            purpose, what = entry.whose(move.source, move.target, "purpose"), "unexplained-receipt"
            if outward:
                what = "missing-goods" if entry.near(move.source, move.target, "item") else "unexplained-payment"
            named, cell = self.twin.path(purpose) if purpose else [], move.target if outward else move.source
            self.add(named or [None], what, -left if outward else 0, 0 if outward else left, {event.id})
            shares = what == "missing-goods" and self.twin.owned.lacking.get((event.id, cell)) or {None: 1}
            owners = sorted(shares, key=self.twin.owned.numbers.__getitem__)
            first = next((other for other in event.moves if cell in (other.source, other.target)), None)
            team = set() if purpose or not first else self.team(event, self.twin.doer(event, first, event.whose(first.source, first.target, "actor")))
            for owner, part in zip(owners, split(max(left, 0), [shares[owner] for owner in owners])):
                bearers = set(self.twin.path(owner) if owner else team) - set(named)
                self.add(bearers if part else (), what, -part if outward else 0, 0 if outward else part, {event.id})
        burdens = defaultdict(list)
        for entry, _, cell, mark, amount in self.twin.strewn:
            if code(cell) == "out:missing" and self.twin.inside(self.named[entry]):
                for up in self.twin.path(mark.purpose) if mark.purpose else ():
                    burdens[up].append((entry, mark.unit, amount))
        self.settle("missing-goods", burdens)

    def elsewhere(self):
        twin, sums, burdens = self.twin, defaultdict(list), defaultdict(list)
        for entry, _, cell, owner, amount, root in twin.owned.used:
            named = self.named[entry].dim(cell, "purpose")
            if named and owner and kind(cell) == "money" and twin.inside(self.named[entry]) and not (root and self.tested(*root)):
                for up in self.sellers(owner, named):
                    sums[up].append((entry, amount))
        for up, rows in sums.items():
            low = sum(amount for _, amount in rows)
            self.add([up] if low > 0 else (), "loss-elsewhere", -low, 0, {entry for entry, _ in rows})
        for entry, _, cell, mark, amount in twin.strewn:
            named = self.named[entry].dim(cell, "purpose")
            if named and mark.purpose and code(cell) != "out:missing" and twin.inside(self.named[entry]):
                for up in self.sellers(mark.purpose, named):
                    burdens[up].append((entry, mark.unit, amount))
        self.settle("loss-elsewhere", burdens)

    def sellers(self, owner, named):
        return [up for up in self.twin.path(owner) if up not in self.twin.path(named) and self.twin.known_as.get(up, {}).get("aim") == "earn"]

    def tested(self, entry, at):
        event = self.named[entry]
        cell, _ = price(event, event.moves[at]) or (None, None)
        return cell is not None and self.twin.inside(event) and self.risky(event.dealer(cell))

    def nameless(self, entry):
        free = lambda cell: entry.dim(cell, "purpose") is None
        rows = [row for row in self.twin.strewn if row[0] == entry.id and code(row[2]) != "out:missing" and free(row[2])] if entry.id in self.named else []
        parts = defaultdict(Heap)
        for at, move in enumerate(entry.moves):
            who = self.twin.doer(entry, move, entry.whose(move.source, move.target, "actor"))
            parts[who] = parts[who].plus(self.heap(entry, move, free))._replace(units=summed(parts[who].units, *(Counter({row[3].unit: row[4]}) for row in rows if row[1] == at)))
            parts[who] = parts[who]._replace(maybe=parts[who].maybe + self.settled[entry.id, at] * any((parts[who].risky, parts[who].maybe)))
        parts = {who: part for who, part in parts.items() if any(any(sums.values()) if isinstance(sums, Counter) else sums for sums in part)}
        teams = {who: self.team(entry, who) for who in parts}
        doers = [self.twin.doer(entry, move, entry.whose(move.source, move.target, "actor")) for move in entry.moves]
        used = [row for row in self.twin.owned.used if row[0] == entry.id and free(row[2])] if parts and entry.id in self.named else []
        owners = [row[3] for row in used] + [row[3].purpose for row in rows]
        for name in set().union(*teams.values(), *(self.twin.path(owner) for owner in owners if owner)) if parts else ():
            crew, own, rest = {who for who, team in teams.items() if name in team}, Heap(), Heap()
            for who, part in parts.items():
                own, rest = (own.plus(part), rest) if who in crew else (own, rest.plus(part))
            left = lambda lines: [row for row in lines if doers[row[1]] not in crew]
            self.weigh(entry, name, own.plus(self.goods(name, left(used), left(rows), rest)))

    def heap(self, entry, move, free):
        result = sales = risky = maybe = 0
        ends = [(move.source, 1, move.amount), (move.target, -1, move.amount)]
        results = Counter({unit(cell): -sign * amount for cell, sign, amount in ends if code(cell) == "outcome:achieved" and free(cell) and entry.evidence and move.basis != "asserted"})
        if kind(move.target) == "money":
            result = sum(sign * amount for cell, sign, amount in ends if about(cell).element in ("Revenue", "Expense") and free(cell))
            sales = sum(sign * amount for cell, sign, amount in ends if code(cell) in SALES and free(cell))
            cell, sign = thing(entry, move) or (None, 0)
            sales += sign * move.amount if cell and free(cell) else 0
            sales += move.amount if regained(entry, move) and free(move.source) else 0
            cell, sign = price(entry, move) or (None, 0)
            if cell and free(cell) and self.risky(entry.dealer(cell)):
                vague = code(move.target) in CLAIMS or self.credited(entry.dim(move.target, "lot")) if regained(entry, move) else self.testable(entry, cell)
                risky, maybe = (0, max(0, sign) * move.amount) if vague else (sign * move.amount, 0)
        return Heap(result, sales, risky, maybe, Counter(), results)

    def credited(self, deal):
        return deal in self.named and any(code(move.target) in CLAIMS for move in self.named[deal].moves)

    def testable(self, entry, cell):
        bids = any((row["item"], row["side"]) == (entry.dim(cell, "item"), "bid") for row in self.twin.policy["quotes"])
        backs = lambda other, move: (price(other, move) or (None, 0))[1] < 0 and other.dealer(price(other, move)[0]) == entry.dealer(cell)
        return entry.id in self.named and (bids or any(backs(other, move) for other in self.twin.entries for move in other.moves))

    def goods(self, name, used, rows, whole):
        mine = lambda owner: bool(owner) and name in self.twin.path(owner)
        used = [row for row in used if kind(row[2]) == "money"] or used
        total, own = sum(row[4] for row in used), sum(row[4] for row in used if mine(row[3]))
        part = lambda amount: 0 if not total else nearest(abs(amount * own), 1, abs(total)) * (1 if amount * own * total > 0 else -1)
        units = summed(*(Counter({mark.unit: amount}) for _, _, _, mark, amount in rows if mine(mark.purpose)))
        return Heap(*(part(amount) for amount in (whole.result, whole.sales, whole.risky, whole.maybe)), units)

    def weigh(self, entry, name, part):
        goals = {f"metric:{goal['metric']}" for goal in self.twin.known_as.get(name, {}).get("goals", []) if int(goal["amount"])}
        cost, high = self.cost(name, part.units), max(0, part.result)
        least, low = (None, None) if cost is None else sorted(min(0, min(part.result, part.result - risky) - cost) for risky in (part.risky + part.maybe, part.risky))
        if part.maybe and low != least:
            self.vague[name] += WEEK * WEEK if part.units else low - least
        if low == 0 and not high and not part.sales and not any(amount and what in goals for what, amount in part.results.items()):
            return
        if low != 0:
            self.take(name, part.units)
        self.add([name], "no-purpose", low, high, {entry.id})


def summed(*many):
    out = Counter()
    for one in many:
        out.update(one)
    return out


def thing(entry, move):
    out = [other.source.lot for other in entry.moves if code(other.target) == "out:sold" and code(other.source) == IN_SERVICE]
    back = [other.target.lot for other in entry.moves if code(other.source) == "out:sold" and code(other.target) == IN_SERVICE]
    sells = any(code(other.target) == "out:sold" and about(other.source).element == "Held" for other in entry.moves)
    undoes = any(code(other.source) == "out:sold" and about(other.target).element == "Held" for other in entry.moves)
    net = Counter()
    for other in entry.moves:
        net[other.source.lot] += other.amount * ((spot(other.source), spot(other.target)) == ("right", "purse"))
        net[other.target.lot] -= other.amount * ((spot(other.source), spot(other.target)) == ("purse", "right"))
    passed = lambda cell, way: net[cell.lot] * way > 0 and (spot(cell) == "right" or code(cell) == "revenue:gain")
    if spot(move.target) == "purse" and (sells and code(move.source) == "revenue:gain" and not regained(entry, move) or spot(move.source) == "plant" and move.source.lot in out or passed(move.source, 1)):
        return move.source, 1
    if spot(move.source) == "purse" and (undoes and code(move.target) == "revenue:gain" or spot(move.target) == "plant" and move.target.lot in back or entry.kind == "sell" and passed(move.target, -1)):
        return move.target, -1
    return None


def regained(entry, move):
    kept = lambda cell: about(cell).element == "Held" and code(cell) != "held:away"
    back = {item_of(unit(other.target)) for other in entry.moves if kept(other.source) and code(other.target) in ("in:bought", "in:given") or code(other.source) == "held:away" and kept(other.target)}
    return code(move.source) == "revenue:gain" and spot(move.target) == "purse" and move.source.item in back


def goes(move):
    return kind(move.target) == "goods" and about(move.source).element == "Held" and code(move.target) in ("in:bought", "in:given")


def settled(entry, move, pool):
    away = any(goes(other) and pool(other.source) == pool(move.source) for other in entry.moves)
    return away and kind(move.target) == "money" and move.basis != "allocated"


def bought(moves, what):
    stock = lambda cell: spot(cell) == "stock" and f"item:{cell.item}" == what
    units = sum(move.amount * (goes(move._replace(source=move.target, target=move.source)) - goes(move)) for move in moves if unit(move.target) == what)
    return units, sum((stock(move.target) - stock(move.source)) * move.amount for move in moves if kind(move.target) == "money")


def price(entry, move):
    gives, takes = code(move.source) in SALES, code(move.target) in SALES
    return None if gives and takes else (move.source, 1) if gives or regained(entry, move) else (move.target, -1) if takes else thing(entry, move)


DAY, WEEK, UNSAID = 86_400_000, 7 * 86_400_000, "a friend's price or a lost claim decides"
SALES = ("revenue:goods", "revenue:service", "revenue:interest")
AGAIN = ("same-receipt", "no-evidence", "no-time", "friend-owes")
ASTRAY = ("unexplained-receipt", "unexplained-payment", "missing-goods", "loss-elsewhere", "no-purpose")
ROLLED = ("back", "used", "lost", "unexplained", "result", "capital", "ownMs", "idleMs", "fullMs", "forgone")
CUTS = {"place": "place", "pilot": "actor", "item": "item", "party": "party"}
CLAIMS = ("asset:receivable", "asset:allowance", "asset:advance", "asset:lent")
OURS = ("asset:restricted", "held:transit", "held:reserved", "held:job")
SPENT = {row.line for row in CHART.values() if row.element == "Expense"}
WAITS = {row.line for name, row in CHART.items() if row.element == "Liability" or name in AWAITED} - {"in-job"}
WRONG = {"receivables": "owed-by-us", "advances": "owed-by-us", "loans": "owed-by-us", "with-others": "owed-by-us", **{row.line: "owed-to-us" for row in CHART.values() if row.element == "Liability"}}


def filled(sums):
    return {key: amount for key, amount in sums.items() if amount}


def told(page):
    nodes = {row["id"]: tuple(row[key] for key in ("account", "unit", "place", "item", "lot", "party")) for row in page["nodes"]}
    amounts = lambda rows, *keys: {tuple(row[key] for key in keys): int(row["amount"]) for row in rows}
    lines = lambda row: {(side, line["nature"], line["word"], line["unit"], line["item"]): (int(line["amount"]), frozenset(line["entries"]))
        for side in ("back", "in", "lost", "unexplained") for line in row[side] if line["nature"] != "unidentified" and not line["unit"].startswith("metric:")}
    made = lambda row: filled({"amount": int(row["amount"]), "cost": int(row["cost"]), "unpriced": int(row["unpriced"]), "timeMs": int(row["timeMs"]),
        **{("restsOn", more["unit"]): int(more["amount"]) for more in row["restsOn"]}})
    works = {None if row["id"] == "unassigned" else row["id"]: row for row in page["purposes"]}
    parked = [row for row in page["findings"] if row["kind"] == "idle-asset"]
    return {
        "parked": {lot["lot"]: (row["item"], row["place"], int(lot["amount"]), int(lot["sinceMs"])) for row in parked for lot in row.get("lots", [])},
        "idle": {unit: tuple(sum(int(row[key]) for row in parked if row["unit"] == unit) for key in ("amount", "cases")) for unit in {row["unit"] for row in parked}},
        "known": {row["what"]: (int(row["amount"]), int(row["known"])) for row in page["attributed"] if row["what"] in ("trips", "assets")},
        "entries": int(page["entries"]), "corrections": int(page["corrections"]), "undated": page["undated"]["entries"],
        "sources": amounts(page["sources"], "unit", "nature", "line"), "ends": amounts(page["ends"], "unit", "end", "line"),
        "nodes": {nodes[row["id"]]: tuple(int(row[key]) for key in ("in", "out", "opening", "closing")) for row in page["nodes"]},
        "edges": {(nodes[row["from"]], nodes[row["to"]], *(row[key] for key in ("kind", "place", "purpose", "lot", "actor", "party"))): {
            "amount": int(row["amount"]), "evidenced": int(row["evidenced"]), "first": int(row["firstMs"]), "last": int(row["lastMs"]),
            "basis": {key: int(part) for key, part in row["basis"].items()}, "entries": set(row["entries"])} for row in page["edges"]},
        "origins": {row["id"]: (int(row["opening"]), int(row["added"]), {Way(*(way[key] for key in ("end", "line", "word", "item", "place", "lot", "purpose"))):
            (int(way["amount"]), frozenset(way["entries"])) for way in row["ends"]}) for row in page["origins"]},
        "purposes": {name: {
            "lines": lines(row), "full": amounts(row["full"], "purpose", "unit"), "unpriced": amounts(row["unpriced"], "purpose", "unit", "nature"),
            "above": amounts(row["forgone"], "purpose", "item"), "made": {(line["nature"], line["unit"]): made(line) for line in row["made"]}, "into": amounts(row["into"], "nature", "item"),
            **{key: int(row[key]) for key in ("result", "ownMs", "fullMs", "capital")}, "shared": int(row["shared"]["amount"])} for name, row in works.items()},
        "whole": {name: filled({**{key: int(row["whole"][key]) for key in (*ROLLED, "shared")}, "purposes": int(row["whole"]["purposes"]),
            **{("unpriced", more["unit"]): int(more["amount"]) for more in row["whole"]["unpriced"]}}) for name, row in works.items() if row["whole"]},
        "waiting": {(name, *(row[key] for key in ("what", "lot", "party", "place", "unit"))): (int(row["amount"]) * sign, int(row["sinceMs"]), int(row["settled"]) * sign)
            for name, work in works.items() for row in work["waiting"] if row["what"] in WAITS for sign in (-1 if row["side"] == WRONG.get(row["what"]) else 1,)},
        "toDate": {name: filled({**{key: int(row["toDate"][key]) for key in (*ROLLED, "shared") if key != "capital"}, **{("unpriced", more["unit"]): int(more["amount"]) for more in row["toDate"]["unpriced"]}})
            for name, row in works.items() if row["toDate"]},
        "begun": {name: clock(row["begunMs"]) for name, row in works.items()}, "older": {name: row["older"] for name, row in works.items()},
        "again": {(name, span, gap["what"]): (int(gap["low"]), int(gap["high"])) for name, row in works.items() for span, part in (("period", row), ("start", row["toDate"])) if part
            for gap in part["range"]["gaps"] if gap["what"] in AGAIN and (gap["low"], gap["high"]) != ("0", "0")},
        "late": {name: (int(gap["low"]), int(gap["high"]), frozenset(gap["entries"])) for name, row in works.items() for gap in row["range"]["gaps"] if gap["what"] == "late-receipts"},
        "astray": {(name, span, gap["what"]): (clock(gap["low"]), int(gap["high"]), frozenset(gap["entries"])) for name, row in works.items() for span, part in (("period", row), ("start", row["toDate"])) if part
            for gap in part["range"]["gaps"] if gap["what"] in ASTRAY and (gap["low"], gap["high"]) != ("0", "0")},
        "pilots": {row["pilot"]: {**{key: int(row[key]) for key in ("back", "cost", "recordedMs", "idleMs")}, "purposes": {part["purpose"]: (int(part["amount"]), part["alone"])
            for part in row["purposes"]}, "entries": set(row["entries"])} for row in page["pilots"]},
        "cuts": {cut["by"]: {row["id"]: filled({"placed": int(cut["by"] == "pilot" and row["id"] is not None and row["capital"] is not None),
            **{key: int(row[key] or 0) for key in ("back", "used", "lost", "unexplained", "workMs", "capital", "average")}}) for row in cut["rows"]} for cut in page["cuts"]},
        "authority": {name: {**{key: clock(row["authority"][key]) for key in ("charged", "committed", "remaining", "delegated")},
            **{key: tuple(int(row["authority"][key][part]) for part in ("charged", "committed")) for key in ("direct", "inPeriod")},
            "toOfficer": {fee["officer"]: (int(fee["amount"]), int(fee["timeMs"])) for fee in row["authority"]["toOfficer"]}} for name, row in works.items() if row["authority"]},
        "ties": {**{(name, "own"): int(row["average"]) for name, row in works.items()}, **{(name, "whole"): int(row["whole"]["average"]) for name, row in works.items() if row["whole"]}},
        "watches": {name: {"places": set(row["watch"]["places"]), **{when: {**{key: int(row["watch"][when][key]) for key in ("ownMs", "used", "lost", "placeless")},
            "unpriced": {more["unit"]: int(more["amount"]) for more in row["watch"][when]["unpriced"]}, "entries": set(row["watch"][when]["entries"]),
            "stake": row["watch"][when]["stake"] and {**row["watch"][when]["stake"], **{key: int(row["watch"][when]["stake"][key]) for key in ("amount", "carried")},
                "unpriced": {more["unit"]: int(more["amount"]) for more in row["watch"][when]["stake"]["unpriced"]}}} for when in ("before", "now") if row["watch"][when]}}
            for name, row in works.items() if row["watch"]},
        "results": {(name, line["unit"]): tuple(clock(line[key]) for key in ("amount", "total", "claimed", "wholeAmount", "wholeTotal", "wholeBefore", "goal", "lowered"))
            for name, row in works.items() for line in row["back"] if line["unit"].startswith("metric:")}}


def differences(page, twin):
    mine, found, friends = told(page), [], twin["friends"]
    missing = [name for name, row in twin["purposes"].items() if name not in mine["purposes"] and any(row.values())]
    found += [f"purposes {name}: the program leaves it out" for name in missing]
    for part, ours in ((part, ours) for part, ours in twin.items() if part != "friends"):
        theirs = mine[part]
        if part == "purposes":
            ours = {name: {key: ours.get(name, {}).get(key, 0) for key in row} for name, row in theirs.items()}
        if part == "whole":
            ours = {name: ours.get(name, {}) for name in theirs}
        if part == "again":
            ours = {key: ends for key, ends in ours.items() if key[0] in mine["purposes"] or key[0]}
            ours, theirs = ({key: ends for key, ends in side.items() if ours.get(key) != UNSAID} for side in (ours, theirs))
        if part == "astray" and friends:
            ours, theirs = ({key: row[1] for key, row in side.items() if row[1]} for side in (ours, theirs))
        elif part == "astray":
            within = lambda key, low, high: (theirs.get(key) or (0, 0))[1] == high and (theirs.get(key) or (0, 0))[0] is not None and low[0] <= (theirs.get(key) or (0, 0))[0] <= low[1]
            near = {key for key, row in ours.items() if isinstance(row[0], tuple) and within(key, *row[:2])}
            ours, theirs = ({key: row for key, row in side.items() if key not in near} for side in (ours, theirs))
        if part in ("parked", "begun", "older", "ties"):
            ours = {name: ours.get(name) for name in theirs}
        found += [f"{part} {name}: program {theirs.get(name)} twin {ours.get(name)}" for name in ours.keys() | theirs.keys() if theirs.get(name) != ours.get(name)] \
            if isinstance(ours, dict) else [f"{part}: program {theirs} twin {ours}"] * (theirs != ours)
    return sorted(found)
