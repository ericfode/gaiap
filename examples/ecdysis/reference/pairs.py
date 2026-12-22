"""Turns the legs of one fact into pairs: one amount that leaves one place or cause and arrives at one other."""
import collections
import re

from rows import need

HELD = {"cash", "escrow", "claim", "goods", "plant", "between", "guest", "gap"}
NOBODY, GUESSED = "equity:unattributed", "guessed"
CREDIT = 100
Pair = collections.namedtuple("Pair", "unit amount source sink order base pilot deal word", defaults=[None, None])


def line(unit, amount, hold, /, **more):
    if unit == "cr":
        return {**hold, "amount": str(amount)}
    return {"item": unit[5:], "units": str(amount), **hold, **more}


def common(one, other):
    return max(min(one, other), 0) or min(max(one, other), 0)


def nearest(amount, part, whole):
    return (2 * amount * part + whole) // (2 * whole)


def shares(amount, parts):
    passed = shared = 0
    for part in parts:
        passed += part
        share = nearest(amount, passed, sum(parts) or 1) - shared
        shared += share
        yield share


def add(data, unit, one):
    data.setdefault("cash" if unit == "cr" else "goods", []).append(one)


class Cell:
    def __init__(self, role, account, row, place=None, lot=None, gap=None):
        self.role, self.account, self.row, self.place, self.lot, self.gap = role, account, row, place, lot, gap
        self.early = account.startswith("stock:self_transfer:")

    def into(self, lot):
        return Cell(self.role, self.account, self.row, self.place, lot)

    def explaining(self, gap):
        return Cell("gap", self.account, self.row, gap=gap)

    @property
    def hold(self):
        return {"lot": self.lot} if self.lot else {"place": self.place}

    @property
    def held(self):
        return self.role in HELD

    @property
    def bids(self):
        return (self.lot or "").startswith("bids:")

    @property
    def offered(self):
        return (self.lot or "").startswith(("bids:", "asks:"))

    @property
    def open(self):
        return self.role in ("cash", "goods") and not self.lot

    @property
    def key(self):
        if self.role == "gap":
            return self.role, self.gap and self.gap.id, None
        return (self.role, self.place, self.lot) if self.held else (self.role, self.account, None)


class Lot:
    def __init__(self, begins, place=None, party=None):
        self.begins, self.place, self.party, self.holds = begins, place, party, collections.Counter()


class Offer:
    def __init__(self, worth, tax, old=None):
        self.worth, self.tax, self.gone, self.kept = worth, tax, 0, (0, 0)
        self.fills, self.spent = (old.fills, old.spent) if old else (0, 0)

    @property
    def waits(self):
        worth, tax = self.kept
        return worth + self.worth - self.gone, tax + self.tax - nearest(self.tax, self.gone, self.worth or 1)

    def fill(self, part):
        tax = self.waits[1]
        self.gone += part
        self.fills += 1
        self.spent += tax - self.waits[1]
        return tax - self.waits[1]

    def last(self, part):
        tax = self.fill(part)
        rest = sum(self.waits)
        return tax + rest if rest <= CREDIT * self.fills else tax

    def divided(self, fills, back):
        rest = Offer(*self.waits, self)
        tax = sum(map(rest.fill, fills))
        more = rest.over(back)
        more = more if more < sum(fills, tax) else tax
        part = Offer(sum(fills), tax - more, self)
        part.kept = rest.waits[0], rest.waits[1] + more
        return part if more else self

    def over(self, back):
        worth, tax = self.waits
        more = back - worth - tax
        return more if -min(tax, CREDIT * self.fills) <= more <= min(self.spent, CREDIT * self.fills) else 0


class Unpaid(collections.namedtuple("Unpaid", "offer gap price")):
    def paid(self, fills):
        rest = Offer(*self.offer.waits, self.offer)
        ends = [rest.fill] * (len(fills) - 1) + [rest.fill if self.price else rest.last]
        worths = [fill.worth for fill in fills]
        return shares(sum(worths) + sum(end(worth) for end, worth in zip(ends, worths)), worths)


class Ending:
    def __init__(self, lot, offers):
        self.lot, self.purse = lot, None
        self.most = sum(min(back, sum(offer.waits)) for offer, back in offers)
        self.less = sum(max(offer.over(back), 0) for offer, back in offers)

    def take(self, amount, where):
        part, less = min(amount, self.most), 0
        if where.role == "cash":
            self.purse, less = where, min(amount - part, self.less)
        self.most, self.less = self.most - part, self.less - less
        return part, less


class Plant(Lot):
    def __init__(self, item, place=None):
        super().__init__("plant", place)
        self.item = item


class Gap:
    def __init__(self, id, at, how, where, unit, left):
        self.id, self.at, self.how, self.where, self.unit, self.left = id, at, how, where, unit, left


def cell(register, fact, leg):
    row, names = register.find(leg["account_id"], leg["unit"])
    same = next((case["same"] for case in row.get("when", []) if "same" in case and fact.causes & set(case["causes"])), None)
    if same:
        return cell(register, fact, {**leg, "account_id": same.format(**names)})
    if leg.get("suspense_root_id") and (row.get("in"), row.get("out")) == ("found", "missing"):
        return Cell("gap", leg["account_id"], row)
    fill = {**names, "by": leg["pilot_id"] or fact.pilot or fact.nobody, "base_id": fact.named("base_id") or leg["base_id"] or fact.place or fact.nowhere}
    new = (leg["amount"] > 0) != (row["role"] == "guest")
    named = {"commission_id": fact.commission, **{key: fact.named(key) for key in ("shipment_id", "mission_id", "facility_id")}}
    fill |= {key: id or (fact.id if new else "?") for key, id in named.items()}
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
    return linked(made, None in fact.causes or any("order" in cause for cause in fact.causes))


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
    return [list(run.values()) for run in sums.values()]


def matched(run):
    sides = collections.defaultdict(list)
    for amount, leg, at in run:
        sides[at.held, amount > 0].append([abs(amount), leg, at])
    for giving, taking in ((False, True), (True, True), (True, False), (False, False)):
        for amount, (_, one, source), (_, two, sink) in met(sides[giving, False], sides[taking, True]):
            yield Pair(one["unit"], amount, source, sink, *(one[key] or two[key] for key in ("order_id", "base_id", "pilot_id")))


def met(gives, takes):
    for give in gives:
        for take in takes:
            amount = min(give[0], take[0])
            if amount:
                give[0] -= amount
                take[0] -= amount
                yield amount, give, take


def linked(made, offered):
    ways = {(pair.unit, pair.sink.key) for pair in made if not pair.sink.held}
    ways &= {(pair.unit, pair.source.key) for pair in made}
    for unit, key in sorted(ways):
        ins = [[pair.amount, pair] for pair in made if (pair.unit, pair.sink.key) == (unit, key) and (offered or not pair.source.offered)]
        outs = [[pair.amount, pair] for pair in made if (pair.unit, pair.source.key) == (unit, key) and (offered or not pair.sink.offered)]
        rest = [pair for pair in made if all(pair is not one for _, one in ins + outs)]
        for amount, (_, a), (_, b) in met(ins, outs):
            word = GUESSED if key[1].startswith(NOBODY) else None
            rest.append(Pair(unit, amount, a.source, b.sink, a.order or b.order, a.base or b.base, a.pilot or b.pilot, word=word))
        made = rest + [pair._replace(amount=amount) for amount, pair in ins + outs if amount]
    return made
