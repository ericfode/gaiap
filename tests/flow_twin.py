"""Work out the tables of gaiap flows a second time from the rules in docs/flows.md, by a list of every part that ever moved and with fractions of a unit."""

import json
import re
from collections import Counter, defaultdict, namedtuple
from pathlib import Path

BOOK = Path(__file__).resolve().parents[1] / "crates" / "ledger" / "src" / "chart.rt"
ROW = re.compile(r'(row|contra|once)\("([^"]+)",(?: (\w+),)? "([^"]+)", \w+(?:, "(\w+)")?\)')
DIMS = {"place": "p", "item": "i", "lot": "l", "purpose": "q", "actor": "a", "party": "w"}
MONEY = ("Asset", "Liability", "Equity", "Revenue", "Expense")
OURS = ("stock", "job", "plant", "right")
WORK = ("run", "job", "build", "parcel")
LOSES = ("lost", "wasted", "unexplained")
DUST = 1e-6
ENDS = {"expense:goods": "sold", "out:sold": "sold", "out:spent": "made-into", "expense:aid": "given", "out:given": "given", "expense:tax": "taxed", "expense:penalty": "taxed",
    "expense:interest": "paid-out", "equity:distributed": "paid-out", "expense:idle": "wasted", "expense:waste": "wasted", "expense:loss": "lost", "expense:shrinkage": "lost",
    "expense:impairment": "lost", "expense:credit": "lost", "out:lost": "lost", "out:missing": "unexplained", "equity:unidentified": "unexplained"}
SPOTS = {"asset:stock": "stock", "asset:writedown": "stock", "asset:wip": "job", "asset:plant": "plant", "asset:wear": "plant", "asset:right": "right", "equity:distributed": "end"}
SIDES = {"Asset": "purse", "Liability": "purse", "Equity": "outside", "Revenue": "outside", "In": "outside", "Expense": "end", "Out": "end", "Held": "goods"}
KINDS = {"Time": "time", "Operator": "operator", "Outcome": "metric", "Custody": "paper", "Register": "paper"}
SAME = {"unidentified": "unexplained", "unexplained-gain": "unexplained", "unexplained-loss": "unexplained", "plant": "equipment"}

Class = namedtuple("Class", "element line takes")
Cell = namedtuple("Cell", "unit account place item lot purpose actor party")
Move = namedtuple("Move", "amount near far clears")
Entry = namedtuple("Entry", "id kind time at moves")
Label = namedtuple("Label", "origin born owner load asked")
Load = namedtuple("Load", "lot item place")
Pot = namedtuple("Pot", "spot code unit tail item place lot job party")
Turn = namedtuple("Turn", "rank move near far kind job lot place was end inside")
Part = namedtuple("Part", "turn old new amount filled", defaults=(False,))
NOBODY = Load(None, None, None)


def chart():
    return {code: Class("Asset" if kind == "contra" else element, line, "pilqaw" if kind == "once" else takes) for kind, code, element, line, takes in ROW.findall(BOOK.read_text())}


CHART = chart()


def code(cell):
    return ":".join(cell.account.split(":")[:2])


def tail(cell):
    return cell.account[len(code(cell)) + 1:]


def element(cell):
    return CHART[code(cell)].element


def kind(cell):
    if element(cell) in MONEY:
        return "cost"
    return KINDS.get(element(cell)) or ("units" if cell.unit.startswith("item:") else "unpriced")


def good(cell):
    head, _, rest = cell.unit.partition(":")
    return rest if head in ("item", "unpriced") else cell.item


def spot(cell):
    if kind(cell) in KINDS.values():
        return "beside"
    if cell.account.startswith("asset:plant:building"):
        return "job"
    if code(cell) == "equity:unidentified" and cell.item:
        return "end"
    return SPOTS.get(code(cell)) or SIDES[element(cell)]


def ending(name):
    return ENDS.get(name, "used")


def line(name):
    return SAME.get(CHART[name].line, CHART[name].line)


def names(name, detail, item):
    word = re.sub(r"^building:?", "", detail)
    head, _, rest = word.partition(":")
    if CHART[name].element == "Asset" and f"expense:{head}" in CHART:
        return line(f"expense:{head}"), rest or None
    what = word or item or None
    return line(name), None if what == line(name) else what


def called(cell):
    return names(code(cell), tail(cell), good(cell))


def cell(unit, side, at):
    takes = CHART[":".join(side["account"].split(":")[:2])].takes
    return Cell(unit, side["account"], *((side[name] if name in side else at.get(name)) if mark in takes else None for name, mark in DIMS.items()))


def moves(row):
    return [Move(int(move["amount"]), *(cell(move["unit"], move[side], row["at"]) for side in ("from", "to")), move["clears"]) for move in row["moves"]]


class Sums(Counter):
    def __init__(self):
        super().__init__()
        self.now, self.first, self.last, self.loose = None, {}, {}, Counter()

    def __setitem__(self, way, size):
        if self.now is not None:
            self.first.setdefault(way, self.now)
            self.first[way], self.last[way] = min(self.first[way], self.now), max(self.last.get(way, 0), self.now)
        super().__setitem__(way, size)


class Twin:
    def __init__(self, text, policy, asked=None):
        self.policy, self.period, self.asked = {"purposes": [], "places": [], "quotes": [], "keep": [], **policy}, {name: int(ms) for name, ms in policy["period"].items()}, asked
        self.rows = {row["id"]: row for row in map(json.loads, text.splitlines())}
        self.entries, self.undated = [], []
        self.gather()
        self.start = sum(entry.time <= self.period["fromMs"] for entry in self.entries)
        self.place = (lambda name: None) if policy.get("pools") == "entity" else (lambda name: name)
        cells = [cell for entry in self.rows.values() for move in moves(entry) for cell in (move.near, move.far)]
        self.apart = {(self.place(cell.place), good(cell), cell.lot) for cell in cells if spot(cell) == "stock" and cell.lot}
        self.works = {}
        for rank in range(len(self.entries)):
            self.follow(rank)
        self.pots, self.short, self.parts, self.opening = defaultdict(Counter), Counter(), [], []
        self.births, self.touched, self.takers, self.latest, self.actors = [], {}, defaultdict(Counter), {}, defaultdict(set)
        self.play()

    def root(self, row):
        while row["corrects"]:
            row = self.rows[row["corrects"]]
        return row

    def gather(self):
        chains, order = defaultdict(list), {name: at for at, name in enumerate(self.rows)}
        for row in self.rows.values():
            if int(row["effectiveMs"] or 0) <= self.period["toMs"] and int(row["admittedMs"] or 0) <= self.period["knownByMs"]:
                chains[self.root(row)["id"]].append(row)
        found = []
        for name, chain in chains.items():
            if any(row["effectiveMs"] is None or row["admittedMs"] is None for row in chain):
                self.undated.append(name)
            elif chain[0]["id"] == name:
                found.append((int(chain[0]["effectiveMs"]), order[name], sorted(chain, key=lambda row: row["revision"])))
        self.undated.sort()
        for time, _, chain in sorted(found, key=lambda row: row[:2]):
            said = next((row for row in reversed(chain) if not re.search(r"/r\d+$", row["id"])), chain[0])
            kept = moves(chain[0]) if len(chain) == 1 else self.settled(chain)
            self.entries.append(Entry(said["id"], chain[-1]["kind"], time, {name: chain[-1]["at"].get(name) for name in DIMS}, kept))

    def settled(self, chain):
        sums, ids = {}, {row["id"] for row in chain}
        for move in [move for row in chain for move in moves(row)]:
            clears = None if move.clears and move.clears.rpartition(":")[0] in ids else move.clears
            key = (frozenset((move.near, move.far)), clears)
            first, total = sums.get(key, (move._replace(clears=clears), 0))
            sums[key] = first, total + (move.amount if move.near == first.near else -move.amount)
        return [Move(abs(total), *((first.near, first.far) if total > 0 else (first.far, first.near)), first.clears) for first, total in sums.values() if total]

    def named_job(self, entry, move):
        for cell in (move.far, move.near):
            if "q" in CHART[code(cell)].takes:
                return cell.purpose
        return entry.at["purpose"]

    def lot(self, entry, move):
        return next((lot for lot in (move.far.lot, move.near.lot, entry.at["lot"]) if lot in self.works), None)

    def job(self, entry, move):
        lot = self.lot(entry, move)
        return self.named_job(entry, move) or (self.works[lot]["job"] if lot else None)

    def follow(self, rank):
        entry, ship = self.entries[rank], None
        for move in entry.moves:
            for cell, opens in ((move.near, False), (move.far, True)):
                mark = code(cell) == "memo:open"
                ship = cell.lot if mark and tail(cell) == "busy" and opens and cell.lot else ship
                shell = mark and tail(cell) in WORK
                if not cell.lot or not shell and spot(cell) != "job":
                    continue
                job = self.named_job(entry, move)
                work = self.works.setdefault(cell.lot, {"kind": "job", "job": job, "ship": None, "begun": entry.time, "ended": entry.time, "first": rank, "marked": False})
                if shell:
                    work.update(kind=tail(cell), marked=True, ended=None if opens else entry.time)
                work["job"] = work["job"] or job
        for work in [self.works[lot] for lot in {self.lot(entry, move) for move in entry.moves} if lot]:
            work.update(last=rank, ended=work["ended"] if work["marked"] else entry.time)
        if ship and entry.at["lot"] in self.works:
            self.works[entry.at["lot"]]["ship"] = ship

    def pot(self, cell):
        where, name = spot(cell), code(cell)
        if where in ("outside", "purse", "beside"):
            return None
        if where == "stock":
            return Pot(where, "asset:stock", cell.unit, "", good(cell), self.place(cell.place), cell.lot, None, None)
        if name == "held:reserved" and (self.place(cell.place), good(cell), cell.lot) not in self.apart:
            return Pot(where, "held:free", cell.unit, "", good(cell), cell.place, None, None, None)
        if where == "end":
            return Pot(where, name, cell.unit, tail(cell), good(cell), None, None, cell.purpose, None)
        return Pot(where, "asset:plant" if where == "plant" else name, cell.unit, tail(cell), good(cell), cell.place, cell.lot, None, cell.party)

    def turns(self, rank):
        entry = self.entries[rank]
        near = lambda move, name: entry.at[name] or getattr(move.far, name) or getattr(move.near, name)
        out = []
        for move in entry.moves:
            one, other = self.pot(move.near), self.pot(move.far)
            end = ending(other.code) if other and other.spot == "end" else None if other else "unexplained" if code(move.far) == "equity:unidentified" else "returned"
            out.append(Turn(rank, move, one, other, kind(move.far), self.job(entry, move), self.lot(entry, move), near(move, "place"), ending(one.code) if one and one.spot == "end" else None, end,
                rank >= self.start))
        return out

    def play(self):
        for rank in range(len(self.entries)):
            if rank == self.start:
                self.opening = [(pot, label, amount) for pot, label, amount in self.held()]
            early, inputs, late = self.order(rank)
            rest = self.run(early + inputs, False)
            self.run(rest + late, True)
        if self.start == len(self.entries):
            self.opening = [(pot, label, amount) for pot, label, amount in self.held()]

    def held(self):
        return [(pot, label, amount) for pot, labels in self.pots.items() if pot.spot != "end" for label, amount in labels.items() if amount > DUST]

    def order(self, rank):
        turns, at = self.turns(rank), self.entries[rank].at
        makes = lambda turn: turn.far is not None and (turn.far.spot == "job" or turn.end == "made-into")
        inputs = [turn for turn in turns if makes(turn)]
        shops = {turn.move.far.lot or at["lot"] for turn in inputs}
        drawn = {turn.near for turn in inputs}
        while True:
            more = [turn for turn in turns if turn not in inputs and turn.near and turn.near.spot in ("stock", "goods", "plant") and turn.far and turn.far != turn.near and turn.far in drawn]
            if not more:
                break
            inputs += more
            drawn |= {turn.near for turn in more}
        out = [], [], []
        for turn in turns:
            outside = turn.near is None
            product = spot(turn.move.near) == "outside" and spot(turn.move.far) in ("goods", "end") and (turn.move.near.lot or at["lot"]) in shops
            out[1 if turn in inputs else 0 if outside and not product else 2].append(turn)
        return out

    def run(self, waiting, force):
        while waiting:
            later = []
            for turn in waiting:
                if turn.near and turn.near != turn.far and sum(self.pots[turn.near].values()) < turn.move.amount - DUST:
                    later.append(turn)
                else:
                    self.step(turn)
            if len(later) == len(waiting):
                if not force:
                    return later
                self.step(later.pop(0))
            waiting = later
        return []

    def draw(self, turn):
        pot, left, out = self.pots[turn.near], turn.move.amount, Counter()
        lot, job = (None, None) if turn.end == "unexplained" else (turn.lot, turn.job)
        for wanted in (lambda label: lot and label.load.lot == lot, lambda label: job and label.owner == job, lambda label: True):
            rows = {label: amount for label, amount in pot.items() if amount > DUST and wanted(label)}
            whole = sum(rows.values())
            part = min(whole, left)
            for label, amount in rows.items() if part > DUST else ():
                out[label] += amount * part / whole
                pot[label] = amount - amount * part / whole
            left -= part
        return out, left if left > DUST else 0

    def source(self, turn):
        name = code(turn.move.near)
        if spot(turn.move.near) == "purse" or name == "equity:unidentified" and turn.move.clears:
            return "bought" if spot(turn.move.far) in ("stock", "plant", "right") else "paid"
        return line(name)

    def step(self, turn):
        if turn.near == turn.far:
            return
        entry, move = self.entries[turn.rank], turn.move
        own = entry.id == self.asked
        if turn.near is None:
            what = good(move.far) or names(code(move.far), tail(move.far), "")[0]
            label = Label((move.far.unit, self.source(turn), what, turn.place, turn.job, entry.at["party"] or move.far.party or move.near.party), entry.id, turn.job, NOBODY, own)
            drawn = {label: move.amount}
            self.births.append((turn, label, move.amount, True))
        else:
            drawn, short = self.draw(turn)
            if short:
                ends = turn.near.spot == "end"
                self.short[turn.near] += 0 if ends else short
                job, what = None if turn.end == "unexplained" else turn.job, turn.near.item or names(turn.near.code, turn.near.tail, "")[0]
                label = Label((turn.near.unit, "overdrawn", what, turn.near.place, job, None), entry.id, job, NOBODY, own)
                drawn[label] += short
                self.births.append((turn, label, short, not ends))
        self.shelve(turn)
        stays = turn.end == "unexplained" or turn.end in (None, "lost", "wasted", "returned") and not turn.job
        hole = min(self.short[turn.far], move.amount) if turn.far else 0
        self.short[turn.far] -= hole
        for old, amount in drawn.items():
            owner = old.owner if stays else turn.job
            new = old._replace(owner=owner, load=self.load(turn, old, owner), asked=old.asked or own)
            self.parts.append(Part(turn, old, new, amount))
            if hole:
                self.parts.append(Part(turn, old, new, amount * hole / move.amount, True))
            if turn.far:
                self.pots[turn.far][new] += amount - amount * hole / move.amount

    def within(self, pot):
        return pot.lot if pot and pot.spot != "end" and pot.lot in self.works else None

    def load(self, turn, old, owner):
        goes, comes, gives, gets = self.within(turn.far), self.within(turn.near), good(turn.move.near), good(turn.move.far)
        if turn.end is None:
            if goes:
                return Load(goes, None, None)
            if turn.lot and (turn.near is None or comes == turn.lot):
                return Load(turn.lot, gets or None, turn.place if gets else None)
            return old.load if owner == old.owner else NOBODY
        if old.load != NOBODY and turn.end in ("sold", "returned", *LOSES):
            return old.load if old.load.item or not gives else Load(old.load.lot, gives, turn.place)
        return Load(turn.lot, None, None) if turn.lot else NOBODY

    def shelve(self, turn):
        if turn.kind == "cost":
            return
        if turn.far and sum(self.pots[turn.far].values()) < DUST:
            self.touched[turn.far] = turn.rank
        if turn.near:
            self.touched[turn.near] = turn.rank
            if turn.kind == "units" and turn.inside and turn.end not in LOSES:
                self.takers[turn.near][turn.job] += turn.move.amount

    def way(self, pot, owner):
        ends = pot.spot == "end"
        return (ending(pot.code) if ends else "held", *names(pot.code, pot.tail, pot.item), pot.item or None, owner, None if ends else pot.place, None if ends else pot.lot)

    def beyond(self, turn, owner):
        cell = turn.move.far
        return (turn.end, *names(code(cell), tail(cell), good(turn.move.near)), good(turn.move.near) or None, owner, None, None)


def key(origin):
    return ",".join(word or "" for word in origin)


def gap(twin, move):
    if not move.clears:
        return code(move.far) == "equity:unidentified", 1
    name, _, index = move.clears.rpartition(":")
    old = twin.rows[name]
    first = moves(old)[int(index)]
    return code(first.far) == "equity:unidentified", -1 if int(old["effectiveMs"] or 0) > twin.period["fromMs"] else 0


def gaping(move):
    return "equity:unidentified" in (code(move.near), code(move.far))


def tables(twin):
    out, fates, sales = Sums(), defaultdict(Counter), defaultdict(list)

    def ended(turn, label, pot, size):
        way = twin.way(pot, label.owner) if pot else twin.beyond(turn, label.owner)
        name = pot.code if pot else code(turn.move.far)
        if turn.inside:
            out["end", key(label.origin), *way] += size
        if turn.inside and way[0] != "returned" and not name.startswith("equity:unid"):
            book(out, label.origin[0], label.owner, name, names(name, pot.tail if pot else tail(turn.move.far), "" if name.startswith("out:") else way[3])[1], size)

    for turn, old, new, size, filled in twin.parts:
        out.now = turn.rank
        if filled:
            fates[new.load]["returned", turn.kind] += size
            if turn.inside:
                out["end", key(new.origin), "overdrawn", *twin.way(turn.far, new.owner)[1:5], None, None] += size
                if kind_of(turn.far) == "units":
                    arrow(out, turn.far.unit, True, "overdrawn", None, new.owner, size)
            continue
        gives, gets = good(turn.move.near), good(turn.move.far)
        if turn.kind == "cost" and gaping(turn.move):
            hole(twin, out, turn.rank, turn.move, new.owner if turn.near is None else old.owner, size)
        if turn.was:
            fates[old.load][turn.was, turn.kind] -= size
            if turn.was == "sold" and turn.kind == "units":
                sales[turn.rank, gives].append((old.load, size))
            ended(turn, old, turn.near, -size)
        if old.load != new.load:
            passed(twin, out, fates, turn, old, new, size)
        if old.owner != new.owner and turn.near and turn.inside:
            out["handed", old.owner, new.owner, gives or None, turn.place, turn.kind] += size
        if turn.end:
            fates[new.load][turn.end, turn.kind] += size
            if turn.end == "sold" and turn.kind == "units":
                sales[turn.rank, gives].append((new.load, size))
            ended(turn, new, turn.far, size)
            if turn.end in ("lost", "wasted") and turn.kind == "cost" and new.load.lot:
                out["lot", new.load.lot, "lost", *called(turn.move.far), turn.place] += size
    for turn, label, size, new in twin.births:
        out.now = turn.rank
        if turn.inside and new:
            out["origin", key(label.origin), "added"] += size
            if label.origin[1] == "overdrawn" and kind_of(turn.near) == "units":
                arrow(out, label.origin[0], False, "overdrawn", None, label.origin[4], size)
    out.now = None
    for pot, label, size in twin.opening:
        out["origin", key(label.origin), "opening"] += size
        if kind_of(pot) == "units":
            arrow(out, pot.unit, False, "opening", None, None, size)
    for pot, label, size in twin.held():
        out["end", key(label.origin), *twin.way(pot, label.owner)] += size
        fates[label.load]["held", kind_of(pot)] += size
        if kind_of(pot) == "units":
            arrow(out, pot.unit, True, "kept", None, None, size)
        if pot.spot != "goods":
            out["job", label.owner, "stock" if pot.spot == "stock" else "work" if pot.spot == "job" else "equipment"] += size
    raw(twin, out, fates, sales)
    out.now = None
    lots(twin, out, fates)
    shelves(twin, out)
    return out


def kind_of(pot):
    return "cost" if pot.unit == "cr" else "units" if pot.unit.startswith("item:") else "unpriced"


def book(out, unit, job, name, what, size):
    where, head = CHART[name].element, unit.partition(":")
    kind, item = "cost" if unit == "cr" else "units" if head[0] == "item" else "unpriced", head[2] or what
    side = "received" if where == "Revenue" else "lost" if ending(name) in ("lost", "wasted") else "costs"
    if where in ("Revenue", "Expense"):
        out["job", job, side, line(name), what] += size
        out["job", job, "result"] += size if where == "Revenue" else -size
    if where == "In":
        out["job", job, "got", line(name), item, kind] += size
    if where == "Out" and kind == "unpriced" and ending(name) in ("sold", "used", "made-into"):
        out["blank", job, line(name), item] += size
    if where in ("Expense", "Out") and ending(name) == "sold":
        out["job", job, "sold", item or "", kind] += size
    if name == "revenue:goods":
        out["job", job, "sold", item or "", "received"] += size
    if where in ("In", "Out") and kind == "units":
        arrow(out, unit, where == "Out", line(name), what if where == "Out" else None, job, size)


def arrow(out, unit, leaves, name, what, job, size):
    out["went", unit, name, what, job, leaves] += size


def hole(twin, out, rank, move, job, size):
    missing, sign = gap(twin, move)
    if rank >= twin.start and sign:
        entry = twin.entries[rank]
        place = entry.at["place"] or move.far.place or move.near.place
        out["hole", job, place, missing, good(move.near) or good(move.far) or None] += sign * size
        out["job", job, "missing" if missing else "found"] += sign * size
        out["gap", "goods", missing] += sign * size


def passed(twin, out, fates, turn, old, new, size):
    if new.load.item:
        out["lot", new.load.lot, "gave", new.load.item, new.load.place, "out", turn.kind] += size
    if new.load.lot and old.load.lot == new.load.lot and not old.load.item:
        return
    if old.load != NOBODY:
        fates[old.load]["returned", turn.kind] += size
    if not new.load.lot:
        return
    item = good(turn.move.near) if turn.near else None if spot(turn.move.far) == "end" else good(turn.move.far)
    if not item and turn.kind == "cost":
        out["lot", new.load.lot, "costs", *called(turn.move.far), turn.place] += size
        return
    out["lot", new.load.lot, "took", "stock" if turn.near else twin.source(turn), old.owner, item or "", turn.place, turn.kind] += size


def raw(twin, out, fates, sales):
    for rank, entry in enumerate(twin.entries):
        out.now, prices, places, inside = rank, Counter(), {}, rank >= twin.start
        for move in entry.moves:
            job, sides = twin.job(entry, move), {spot(move.near), spot(move.far)}
            if gaping(move) and sides <= {"outside", "purse", "beside"}:
                hole(twin, out, rank, move, job, move.amount)
            for cell, size in ((move.near, move.amount), (move.far, -move.amount)):
                if element(cell) not in ("Revenue", "In"):
                    continue
                name, what = called(cell)
                if inside:
                    book(out, cell.unit, job, code(cell), None if element(cell) == "In" else what, size)
                place = entry.at["place"] or move.far.place or move.near.place
                if code(cell) == "revenue:goods" and sales[rank, good(cell)]:
                    prices[good(cell)] += size
                    places.setdefault(good(cell), place)
                elif element(cell) == "Revenue" and twin.lot(entry, move):
                    out["lot", twin.lot(entry, move), "received", name, what, place] += size
            actor = entry.at["actor"] or move.far.actor or move.near.actor
            if inside and actor:
                twin.actors[job].add(actor)
            money(twin, out, rank, entry, move, job, inside)
        for item, price in prices.items():
            rows = sales[rank, item]
            whole = sum(size for _, size in rows)
            for load, size in rows:
                out.loose["lot", load.lot, "result"] += 4 * abs(price) / whole
                out.loose["lot", load.lot, "gave", load.item, load.place, "received"] += 4 * abs(price) / whole
                if load.lot and not load.item:
                    out["lot", load.lot, "received", "sales", item, places[item]] += price * size / whole
                else:
                    fates[load]["received"] += price * size / whole


def money(twin, out, rank, entry, move, job, inside):
    purse = lambda cell: code(cell) in ("asset:cash", "asset:restricted")
    if kind(move.far) == "cost":
        change = (purse(move.far) - purse(move.near)) * move.amount
        arrow(out, "cr", True, "kept", None, None, change)
        if not inside:
            arrow(out, "cr", False, "opening", None, None, change)
            return
        cells = [cell for cell in (move.near, move.far) if not purse(cell)]
        missing, sign = gap(twin, move) if gaping(move) else (False, 1)
        if gaping(move) and move.clears and sign == -1:
            old = moves(twin.rows[move.clears.rpartition(":")[0]])[int(move.clears.rpartition(":")[2])]
            if purse(old.near) or purse(old.far) or change:
                arrow(out, "cr", missing, "unexplained", None, job, -move.amount)
                out["gap", "credits", missing] -= move.amount
                out["gap", "goods", missing] += move.amount
            if (purse(old.near) or purse(old.far)) and not change:
                other = next(cell for cell in cells if code(cell) != "equity:unidentified")
                arrow(out, "cr", missing, *aside(other), job, move.amount)
            return
        if change:
            far = cells[0]
            back = element(far) == "Revenue" if change < 0 else element(far) == "Expense" or spot(far) == "job"
            arrow(out, "cr", (change < 0) != back, *aside(far), job, -move.amount if back else move.amount)
            if code(far) == "equity:unidentified":
                out["gap", "credits", change < 0] += move.amount
                out["gap", "goods", change < 0] -= move.amount
    for cell, size in ((move.near, -move.amount), (move.far, move.amount)):
        what = kind(cell)
        if what == "time" and code(cell) != "time:available":
            lot = cell.lot or entry.at["lot"]
            ship, state = twin.works[lot]["ship"] if lot in twin.works else lot, code(cell).partition(":")[2]
            if size > 0 and state not in ("idle", "offline"):
                twin.latest[ship] = rank
            if inside:
                out["hours", job, ship, state] += size
        if inside and what == "metric" and code(cell) != "outcome:measured":
            out["reached", job, cell.unit.removeprefix("metric:"), code(cell).partition(":")[2]] += size
        if inside and code(cell) == "operator:spent" and cell.unit in ("tokens", "micro_usd"):
            arrow(out, cell.unit, True, "spent", None, job, size)


def aside(cell):
    if spot(cell) == "purse":
        return "debts" if element(cell) == "Liability" else "claims", CHART[code(cell)].line
    return called(cell)


def lots(twin, out, fates):
    words = {"lost": "lost", "wasted": "lost", "unexplained": "missing", "returned": "passed", "held": "held", "sold": "sold"}
    for load, row in fates.items():
        if not load.lot:
            continue
        for name, size in row.items():
            if name == "received":
                out["lot", load.lot, "result"] += size
                out["lot", load.lot, "gave", load.item, load.place, "received"] += size
                continue
            fate = words.get(name[0], "used")
            if load.item and fate != "used":
                out["lot", load.lot, "gave", load.item, load.place, fate, name[1]] += size
            if name[1] == "cost" and fate == "held":
                out["lot", load.lot, "holds"] += size
            if name[1] == "cost" and fate in ("sold", "used", "lost"):
                out["lot", load.lot, "result"] -= size
    for way, size in list(out.items()):
        if way[0] == "lot" and way[2] == "received":
            out["lot", way[1], "result"] += size
    gone = {lot for lot, work in twin.works.items() if work["ended"] is not None and work["ended"] <= twin.period["fromMs"]}
    for way in [way for way in out if way[0] == "lot" and way[1] in gone]:
        del out[way]


def serves(twin, pot):
    return pot.code == "held:service" and kind_of(pot) == "units" and sum(twin.pots[pot].values()) > DUST


def asset_of(pot):
    return (pot.lot, None, None) if pot.lot else (None, pot.item, pot.place)


def shelves(twin, out):
    weights, served = Counter(), {asset_of(pot) for pot in twin.pots if serves(twin, pot)}
    for pot, labels in twin.pots.items():
        size = sum(amount for amount in labels.values() if amount > DUST)
        if pot.spot == "goods" and pot.code != "held:service" and size:
            out["stock", pot.item, pot.place, pot.lot, kind_of(pot)] += size
            weights[pot.item, pot.place, pot.lot] += size if kind_of(pot) == "units" else -size
            if kind_of(pot) == "units":
                out["stock", pot.item, pot.place, pot.lot, "used"] += sum(twin.takers[pot].values())
    for pot, labels in twin.pots.items():
        size = sum(amount for amount in labels.values() if amount > DUST)
        rows = {spot: max(weight, 0) for spot, weight in weights.items() if (spot[0], twin.place(spot[1]), spot[2]) == (pot.item, pot.place, pot.lot)}
        if pot.spot == "stock" and size and rows:
            whole = sum(rows.values())
            for spot, weight in rows.items():
                out["stock", *spot, "cost"] += size * weight / whole if whole else size / len(rows)
        if pot.spot == "plant" and size and asset_of(pot) in served:
            out["asset", *asset_of(pot), "cost"] += size


def flat(page):
    out = Counter()
    for side in ("credits", "goods"):
        for word in ("Found", "Missing"):
            out["gap", side, word == "Missing"] += int(page["gaps"][side + word])
    for row in page["went"]["rows"]:
        leaves = row["from"] == ("credits" if row["unit"] == "cr" else "stock" if row["unit"].startswith("item:") else "budget")
        out["went", row["unit"], row["to" if leaves else "from"], row["what"], row["job"], leaves] += int(row["amount"])
    for row in page["jobs"]:
        for side in ("received", "costs", "lost"):
            for one in row[side]:
                out["job", row["id"], side, one["name"], one["what"]] += int(one["amount"])
        for side in ("result", "found", "missing", "stock", "work", "equipment"):
            out["job", row["id"], side] += int(row[side])
        for one in row["got"]:
            counts(out, ("job", row["id"], "got", one["how"], one["item"]), one, "units", "unpriced")
        for one in row["sold"]:
            counts(out, ("job", row["id"], "sold", one["item"]), one, "units", "unpriced", "cost", "received")
        for one in row["reached"]:
            counts(out, ("reached", row["id"], one["metric"]), one, "achieved", "claimed")
    for row in page["handed"]["rows"]:
        counts(out, ("handed", row["from"], row["to"], row["item"], row["place"]), row, "units", "unpriced", "cost")
    for row in page["hours"]["rows"]:
        out["hours", row["job"], row["ship"], row["state"]] += int(row["ms"])
    for row in page["lots"]["rows"]:
        for side in ("received", "costs", "lost"):
            for one in row[side]:
                out["lot", row["id"], side, one["name"], one["what"], one["place"]] += int(one["amount"])
        counts(out, ("lot", row["id"]), row, "result", "holds")
        for one in row["took"]:
            counts(out, ("lot", row["id"], "took", one["how"], one["from"], one["item"], one["place"]), one, "units", "unpriced", "cost")
        for one in row["gave"]:
            counts(out, ("lot", row["id"], "gave", one["item"], one["place"], "out"), one, "units", "unpriced", "cost")
            counts(out, ("lot", row["id"], "gave", one["item"], one["place"]), one, "received")
            for fate in ("sold", "passed", "lost", "missing", "held"):
                counts(out, ("lot", row["id"], "gave", one["item"], one["place"], fate), one[fate], "units", "unpriced", "cost")
    for row in page["stock"]["rows"]:
        counts(out, ("stock", row["item"], row["place"], row["lot"]), row, "units", "unpriced", "cost", "used")
    for row in page["assets"]["rows"]:
        out["asset", *((row["id"], None, None) if row["id"] else (None, row["kind"], row["place"])), "cost"] = int(row["cost"])
    for row in page["origins"]["rows"]:
        counts(out, ("origin", row["key"]), row, "opening", "added")
        for one in row["ends"]["rows"]:
            out["end", row["key"], one["end"], one["name"], one["what"], one["item"], one["job"], one["place"], one["lot"]] += int(one["amount"])
    return out


def counts(out, key, row, *names):
    for name in names:
        out[*key, name] += int(row[name] or 0)


def turned(sums):
    out = Counter()
    for key, size in sums.items():
        if key[0] == "went" and size < 0:
            key, size = (*key[:-1], not key[-1]), -size
        out[key] += size
    return out


def rounding(twin):
    return 2 + len(twin.entries) + max([move.amount for entry in twin.entries for move in entry.moves if kind(move.far) == "cost"] or [0]) // 1_000_000


def apart(page, sums, least):
    one, other = flat(page), turned(sums)
    return sorted(((key, one[key], round(other[key], 3)) for key in {*one, *other} if key[0] not in ("hole", "blank") and abs(one[key] - other[key]) > least + sums.loose[key]), key=str)
