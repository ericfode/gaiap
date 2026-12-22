"""The second close on entries of earlier periods that came after the cutoff of their period"""

import collections
import functools

from close_reference import regular


def nearest(amount, span, whole):
    size = (2 * abs(amount) * span + whole) // (2 * whole)
    return -size if amount < 0 else size


class Lately:
    def came_late(self):
        now = self.now
        span, delay = now.end - now.start, now.known - now.end
        began = min((e.admitted for e in self.book.entries if e.admitted is not None), default=0)
        told = {key: int(value) for key, value in (self.p.get("prior") or {}).items()}
        met = told.get("fromMs") if told.get("toMs") == now.start else None
        for e in now.all:
            age = now.start - e.effective
            if span and 0 <= age < 3 * now.stretch and e.kind != "method":
                cutoff = told["knownByMs"] if met is not None and e.effective > met else now.start - age // span * span + delay
                if e.admitted > cutoff >= began:
                    yield 2 - age // now.stretch, e

    @functools.lru_cache(None)
    def lateness(self):
        sums, touched = collections.defaultdict(lambda: [0, 0, 0]), {}
        for slot, e in self.came_late():
            found = {v: d for v, d in self.weigh([touch._replace(during=True) for touch in self.touches(e)]).items() if v in self.board and d}
            for v, d in found.items():
                sums[v][slot] += d
            if slot == 2:
                touched[e] = set(found)
        rows = {}
        for v in (v for v in self.board if any(sums.get(v, ()))):
            repeats = sums[v][2] != 0 and regular(sums[v], sums[v][2])
            rows[v] = (sums[v], repeats, nearest(sums[v][2], self.now.end - self.now.start, self.now.stretch) if repeats else 0)
        moved = {v for v, row in rows.items() if row[2]}
        return rows, [e for e, found in touched.items() if found & moved]

    def sold_late(self, verdict):
        if not self.lateness()[0][verdict][1]:
            return 0
        return nearest(sum(self.sales_of(e, during=True).get(verdict, 0) for slot, e in self.came_late() if slot == 2), self.now.end - self.now.start, self.now.stretch)

    def late(self):
        return [{"verdict": v, "unit": self.board[v].unit, "before": [str(x) for x in before], "repeats": repeats, "amount": str(amount)} for v, (before, repeats, amount) in self.lateness()[0].items()]
