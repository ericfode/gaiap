"""The second close on goods that went back to whoever had sold or given them"""

import collections
import functools

from close_deals import goes, sent
from close_reference import ends, is_cash, of, share
from close_rounds import Returns

LEAVES = ("asset:stock", "asset:writedown", "asset:plant", "asset:wear", "revenue:gain")
Went = collections.namedtuple("Went", "by of item party plant units price paid")


def pays(c):
    return is_cash(c) or of(c).element == "liability" or of(c).line in ("receivables", "advances", "loans")


class Returning:
    @functools.lru_cache(None)
    def gone_home(self, look):
        steps, rows = collections.defaultdict(list), []
        for start in dict.fromkeys(self.book.starts[e.id] for e in look.all if any(goes(m)[1] > 0 for m in e.moves)):
            links = self.deals(look)[start]
            for e, i, (item, units) in ((e, i, goes(m)) for e in links for i, m in enumerate(e.moves)):
                if units > 0 and item in sent(links):
                    steps[start, item].append((e, i, units))
        for by, backs in Returns(self, sorted({start for start, _ in steps}), look).undone:
            whole, units, told = self.received(look, by.start, by.item), 0, 0
            every = by.units if by.plant else sum(back.units for back in backs)
            for back in backs:
                units += back.units
                upto = whole if units == every else share(whole, units, every)
                rows.append(Went(by.start, back.of.start, by.item, by.party, by.plant, back.units, back.price, upto - told))
                told = upto
        return rows, dict(steps)

    def received(self, look, start, item):
        sides = ((c, d, other) for e in self.deals(look)[start] for m in e.moves for (c, d), other in zip(ends(m), (m.b, m.a)))
        return -sum(d for c, d, other in sides if c.item == item and of(c).code in LEAVES and pays(other))
