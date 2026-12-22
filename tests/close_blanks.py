"""The second close on goods without a price: what they cost at worst, and which purpose pays for it"""

import collections
import functools

from close_origins import Pot
from close_counts import SHELVED, in_job
from close_reference import ASIDE, CHART, good, line_at, of, real, share

LOST = ("out:lost", "out:missing")
LINES = {"out:sold": "cost-of-sales", "out:lost": "casualties", "out:given": "aid-given", "out:missing": "unidentified"}


class Ladder:
    def __init__(self, dearest):
        self.dearest, self.taken = dearest, collections.Counter()

    def cost(self, verdict, bag):
        steps = [(self.dearest(item, self.taken[verdict, item] + units), self.dearest(item, self.taken[verdict, item])) for item, units in bag.items() if units > 0]
        return None if any(None in step for step in steps) else sum(upto - told for upto, told in steps)

    def take(self, verdict, bag):
        self.taken.update({(verdict, item): units for item, units in bag.items() if units > 0})


class Bare:
    def charge(self, d, verdicts, bag):
        costs = {}
        for v in verdicts:
            cost = costs[v] = self.ladder.cost(v, bag)
            self.ladder.take(v, bag)
            d.push(v, None if cost is None else -cost, 0)
        return costs.get("earned", 0)

    def borne(self, parts, bag):
        out, pot = collections.defaultdict(collections.Counter), Pot()
        for owner, part in parts.items():
            pot.add(owner, part)
        for item, units in bag.items():
            for owner, part in pot.share(abs(units)).items():
                for name in self.up("purpose", owner) if owner else ():
                    out[name][item] += part if units > 0 else -part
        return out

    def bear(self, d, bags):
        for name, bag in sorted(bags.items()):
            if f"pays:purpose:{name}" in self.board:
                self.charge(d, [f"pays:purpose:{name}"], bag)

    def lies(self, key):
        (unit, place, lot, kept), whole = key, self.lots().get(key)
        near = [c for c in self.book.cells if of(c).element == "held" and good(c.unit)]
        return whole.goods if whole else [c for c in near if good(c.unit)[0] == unit[5:] and not in_job(c) and (c.place, c.lot, SHELVED.get(of(c).code, ASIDE)) == (place, lot, kept)]

    def unpriced_within(self, key, units):
        cells, closing, whole = self.lies(key), self.count_of(key)[3], collections.Counter()
        bare = [c for c in cells if not real(c)]
        for c in bare:
            whole.update(self.goods_gone().kept.get(c, {}))
        if not any(whole.values()) and not self.worth_of(key, closing):
            bare, whole = [c for c in cells if real(c)], collections.Counter()
            for c in bare:
                whole[good(c.unit)[0]] += 0 if self.marked(good(c.unit)[0]) else self.now.last[c]
        bag = {item: share(amount, units, closing) for item, amount in whole.items()}
        return bag, self.borne(self.passing(self.now).rest(bare), bag)

    def unpriced_doubts(self, doubt):
        groups = {}
        for row in self.inputs():
            item, purpose, place = good(row.cell.unit)[0], row.cell.purpose or row.e.at["purpose"], row.cell.place or row.e.at["place"]
            early, mine = row.e.effective <= self.now.start, self.up("purpose", purpose)
            bags = self.borne(self.passing(self.now).took.get(row.by, {}), row.bag) if of(row.cell).code in LOST else {}
            bags = {name: bag for name, bag in bags.items() if name not in mine and (not early or self.lives(name))}
            if early and not bags and not self.orders(purpose):
                continue
            d, ways, owners = groups.setdefault((item, purpose, place, early), (doubt("unpriced-cost", f"item:{item}", item=item, purpose=purpose, place=place), collections.Counter(), collections.defaultdict(collections.Counter)))
            d.amount, d.earlier = d.amount + row.units, early
            d.inputs.update(row.bag)
            ways[of(row.cell).at] += row.units
            d.starts[self.book.starts[row.e.id]] += row.units
            for name, bag in bags.items():
                owners[name].update(bag)
            d.saw(row.e)
        out = []
        for _, (d, ways, owners) in sorted(groups.items(), key=lambda g: g[0]):
            if d.amount <= 0:
                continue
            d.inputs = {name: units for name, units in d.inputs.items() if units > 0}
            cost, gone = self.charge(d, self.orders(d.about["purpose"]) if d.earlier else [v for v in self.named(d.about["purpose"], d.about["place"]) if v in self.board], d.inputs), 0
            d.costs = {v: None if low is None else -low for v, (low, _) in d.shifts.items()}
            self.bear(d, owners)
            for at, units in sorted(ways.items()):
                before = None if cost is None else share(cost, gone, d.amount)
                gone += units
                line = LINES.get(CHART[at].code)
                if line and not d.earlier:
                    d.touch(line_at(line), None if cost is None else share(cost, gone, d.amount) - before)
            out.append(d)
        return out

    @functools.lru_cache(None)
    def bare_exits(self):
        out = collections.defaultdict(list)
        for row in self.inputs():
            if not row.cell.purpose and of(row.cell).code not in LOST:
                out[self.book.starts[row.by[0]]].append(row)
        return out
