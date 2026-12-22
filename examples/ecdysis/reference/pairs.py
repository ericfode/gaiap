"""Turns the legs of one fact into pairs: one amount that leaves one place or cause and arrives at one other."""
import collections
import re

from rows import need

HELD = {"cash", "escrow", "claim", "goods", "plant", "between", "guest", "gap"}
Pair = collections.namedtuple("Pair", "unit amount source sink order base pilot")


def line(unit, amount, hold, /, **more):
    if unit == "cr":
        return {**hold, "amount": str(amount)}
    return {"item": unit[5:], "units": str(amount), **hold, **more}


def add(data, unit, one):
    data.setdefault("cash" if unit == "cr" else "goods", []).append(one)


class Cell:
    def __init__(self, role, account, row, place=None, lot=None, gap=None):
        self.role, self.account, self.row, self.place, self.lot, self.gap = role, account, row, place, lot, gap
        self.early = account.startswith("stock:self_transfer:")

    def into(self, lot):
        return Cell(self.role, self.account, self.row, self.place, lot)

    def explaining(self, gap):
        return Cell(self.role, self.account, self.row, gap=gap)

    @property
    def hold(self):
        return {"lot": self.lot} if self.lot else {"place": self.place}

    @property
    def held(self):
        return self.role in HELD

    @property
    def key(self):
        if self.role == "gap":
            return self.role, self.gap and self.gap.id, None
        return (self.role, self.place, self.lot) if self.held else (self.role, self.account, None)


def cell(register, fact, leg):
    row, names = register.find(leg["account_id"], leg["unit"])
    same = next((case["same"] for case in row.get("when", []) if "same" in case and fact.causes & set(case["causes"])), None)
    if same:
        return cell(register, fact, {**leg, "account_id": same.format(**names)})
    if leg.get("suspense_root_id") and (row.get("in"), row.get("out")) == ("found", "missing"):
        return Cell("gap", leg["account_id"], row)
    fill = {**names, "by": leg["pilot_id"] or fact.pilot or fact.nobody, "base_id": fact.named("base_id") or leg["base_id"] or fact.place or fact.nowhere}
    new = (leg["amount"] > 0) != (row["role"] == "guest")
    for key in ("shipment_id", "mission_id", "commission_id", "facility_id"):
        fill[key] = fact.named(key) or (fact.id if new else "?")
    for hole in re.findall(r"\{(\w+)\}", (row.get("place") or "") + (row.get("lot") or "")):
        need(fill.get(hole), f"{fact.id}: nobody says the {hole} of {leg['account_id']}")
    place, lot = (row[key].format(**fill) if row.get(key) else None for key in ("place", "lot"))
    return Cell(row["role"], leg["account_id"], row, place, lot)


def pairs(register, fact, legs, marks):
    books = []
    for leg in legs:
        if register.find(leg["account_id"], leg["unit"])[0]["role"] == "estimate":
            marks[leg["account_id"]] += leg["amount"]
        else:
            books.append((leg, cell(register, fact, leg)))
    again = any(re.search(r"^late:|\|v\d+$", leg["group_id"]) for leg, _ in books)
    made = [pair for run in (netted(books) if again else runs(fact, books)) for pair in matched(run)]
    return linked(made)


def runs(fact, books):
    waiting = {}
    for leg, at in books:
        run = waiting.setdefault((leg["group_id"], leg["unit"]), [])
        run.append((leg["amount"], leg, at))
        if sum(amount for amount, _, _ in run) == 0:
            yield waiting.pop((leg["group_id"], leg["unit"]))
    need(not waiting, f"{fact.id}: legs without their other side")


def netted(books):
    sums = collections.OrderedDict()
    for leg, at in books:
        old = sums.setdefault(leg["unit"], collections.OrderedDict()).get(at.key, (0, leg, at))
        sums[leg["unit"]][at.key] = (old[0] + leg["amount"], *old[1:])
    return [[one for one in run.values() if one[0]] for run in sums.values()]


def matched(run):
    sides = collections.defaultdict(list)
    for amount, leg, at in run:
        sides[at.held, amount > 0].append([abs(amount), leg, at])
    for giving, taking in ((False, True), (True, True), (True, False), (False, False)):
        for given in sides[giving, False]:
            for taken in sides[taking, True]:
                amount = min(given[0], taken[0])
                if amount:
                    given[0] -= amount
                    taken[0] -= amount
                    one, two = given[1], taken[1]
                    yield Pair(one["unit"], amount, given[2], taken[2], *(one[key] or two[key] for key in ("order_id", "base_id", "pilot_id")))


def linked(made):
    ways = {(pair.unit, pair.sink.key) for pair in made if not pair.sink.held}
    ways &= {(pair.unit, pair.source.key) for pair in made if not pair.source.held}
    for unit, key in sorted(ways):
        ins = [[pair.amount, pair] for pair in made if (pair.unit, pair.sink.key) == (unit, key)]
        outs = [[pair.amount, pair] for pair in made if (pair.unit, pair.source.key) == (unit, key)]
        rest = [pair for pair in made if all(pair is not one for _, one in ins + outs)]
        for one in ins:
            for two in outs:
                amount = min(one[0], two[0])
                if amount:
                    one[0] -= amount
                    two[0] -= amount
                    a, b = one[1], two[1]
                    rest.append(Pair(unit, amount, a.source, b.sink, a.order or b.order, a.base or b.base, a.pilot or b.pilot))
        made = rest + [pair._replace(amount=amount) for amount, pair in ins + outs if amount]
    return made
