"""The second close on what related and unknown parties owe, hold and paid shortly before the end"""

import collections
import functools

from close_deals import THINGS
from close_reference import BY_CODE, CHART, earning, ends, followed, good, line_at, of, real, share, sort_key, word

Loss = collections.namedtuple("Loss", "whole friendly line place purpose amount fair owed")
Rest = collections.namedtuple("Rest", "line cells amount entries")


class Party:
    def __init__(self):
        self.owes, self.came, self.rests, self.bills, self.losses = collections.Counter(), collections.Counter(), [], collections.defaultdict(list), []
        self.paid = self.money = self.above = self.soon = 0
        self.after = collections.Counter()
        self.trail, self.late = [], []

    def rest(self):
        return sum(r.amount for r in self.rests)

    def owed(self, start):
        return sum(amount for _, amount in self.bills.get(start, []))


def oldest_first(parts, *sizes):
    out, parts = [], list(parts)
    for size in sizes:
        out.append([])
        while size and parts:
            e, amount = parts.pop(0)
            part = min(size, amount)
            out[-1].append((e, part))
            size -= part
            if amount > part:
                parts.insert(0, (e, amount - part))
    return out


class Trusting:
    def outside(self, party):
        return self.kind_of(party) in ("related", "unknown")

    def rests_on_them(self, c):
        code = of(c).code
        if code == "asset:restricted" or code == "held:away" and real(c):
            return bool(c.party) and self.outside(c.party)
        return self.kind(c) == "owed-to-us" and self.outside(c.party)

    def solid(self, c):
        return of(c).element in ("asset", "liability", "held") and self.kind(c) != "owed-to-us" and of(c).code != "asset:allowance" and not self.rests_on_them(c)

    def lately(self, e):
        return self.now.end - e.effective <= self.idle

    def cost_cells(self, c):
        home = self.pool_of(self.now, good(c.unit)[0], c.place, c.lot)
        cells = [x for (item, place), own in self.piles().items() for x in own if self.pool_of(self.now, item, place, x.lot) == home]
        return sorted((x for x in cells if of(x).line == "stock"), key=sort_key), self.stocked(cells)

    @functools.lru_cache(None)
    def trusted(self):
        out = collections.defaultdict(Party)
        self.what_they_owe(out)
        self.what_they_paid_in(out)
        for deals, whole in ((self.trades(), False), (self.ever_sold(), True)):
            self.what_they_bought(out, deals, whole)
        told = {party: row for party, row in out.items() if row.paid or row.above or any(row.owes.values())}
        return dict(sorted(told.items(), key=lambda x: (self.kind_of(x[0]) == "unknown", x[0])))

    def what_they_owe(self, out):
        less = collections.Counter()
        for c in self.book.cells:
            if of(c).code == "asset:allowance":
                less[c.lot, c.party] -= self.now.last[c]
        for o in sorted(self.opens(), key=lambda o: sort_key(o.cell)):
            c = o.cell
            if o.wrong or not self.rests_on_them(c):
                continue
            left = o.amount
            if o.kind == "owed-to-us":
                given_up = min(left, max(0, less[c.lot, c.party]))
                less[c.lot, c.party] -= given_up
                left -= given_up
            came = min(o.came, left)
            row, goods = out[c.party], of(c).element == "held"
            cells, units = self.cost_cells(c) if goods else ([c], 1)
            cost = sum(self.now.last[x] for x in cells)
            worth = (lambda amount: share(cost, amount, units)) if goods else (lambda amount: amount)
            line = "stock" if goods else of(c).line
            row.owes[line] += worth(left)
            row.came[line] += worth(left) - worth(left - came)
            _, later, parts = oldest_first(o.parts, o.amount - left, came, left - came)
            row.trail += parts
            for e, amount in [] if goods else later:
                row.after[self.book.starts[e.id]] += amount
            for e, amount in [] if goods else parts:
                row.bills[self.book.starts[e.id]].append((c, amount))
            if worth(left - came):
                row.rests.append(Rest(line, cells, worth(left - came), [e for e, _ in parts]))

    def what_they_paid_in(self, out):
        levels = {}
        for e in (e for e in self.now.all if self.lately(e)):
            for m in e.moves:
                for (c, d), other in zip(ends(m), (m.b, m.a)):
                    gives = of(c).code == "equity:contributed" or of(c).code == "equity:distributed" and d > 0
                    if gives and of(other).element != "equity" and self.outside(c.party):
                        whole, money, seen = levels.get(c.party, (0, 0, []))
                        whole, money = max(0, whole - d), max(0, money - d) if of(other).line not in THINGS else money
                        levels[c.party] = whole, money, (seen + [(e, -d)] if d < 0 else seen) if whole else []
        for party, (whole, money, seen) in levels.items():
            if whole:
                row = out[party]
                starts = {self.book.starts[e.id] for e, _ in seen}
                with_them, later = sum(map(row.owed, starts)), sum(row.after[start] for start in starts)
                row.paid, row.money = max(0, whole - with_them), max(0, min(whole, money) - with_them - later)
                if row.paid:
                    row.trail += seen
                    row.late += [e for e, _ in seen]

    def what_they_bought(self, out, deals, whole):
        bills = collections.defaultdict(list)
        for key in sorted(deals):
            for start, paid, above in deals[key].bills:
                bills[key[2], start].append((key, max(0, paid), max(0, above)))
        for (party, start), pieces in sorted(bills.items()):
            owed, price, first = out[party].owed(start) if party in out else 0, sum(paid for _, paid, _ in pieces), self.book.by_id[start]
            lost, done, told = min(owed, price), 0, 0
            for (_, at, _, _, place, purpose), paid, above in pieces:
                done += paid
                part = share(lost, done, price) - told
                told += part
                if part:
                    line = line_at("disposal-gains") if CHART[at].line == "plant" else at
                    out[party].losses.append(Loss(whole, self.friendly(first), line, place, purpose, part, max(0, part - above), out[party].bills[start]))
            if whole == (first.effective > self.now.start):
                continue
            above, before = max(0, sum(x for _, _, x in pieces) - owed), self.arrived(party, start, price)
            back = min(above, before + (out[party].after[start] if party in out else 0))
            if back > 0:
                out[party].above += back
                out[party].soon += min(above, before)
                out[party].trail.append((first, back))
                out[party].late.append(first)

    def arrived(self, party, start, price):
        links = self.deals(self.now)[start]
        promised = sum(d for e in links for m in e.moves for (c, d), other in zip(ends(m), (m.b, m.a))
                       if self.kind(c) == "owed-to-us" and self.kind(other) != "owed-to-us" and c.party == party)
        at_once = max(0, price - max(0, promised)) if self.lately(self.book.by_id[start]) else 0
        return at_once + sum(self.waiting().settled[e.id, party] for e in links)

    def trust(self):
        out = []
        for party, row in self.trusted().items():
            unpaid = {}
            for x in row.losses:
                if not x.whole:
                    sums = unpaid.setdefault((x.line, x.place, x.purpose), [0, 0])
                    sums[0] += x.amount
                    sums[1] += x.fair
            order = lambda line: BY_CODE["asset:stock"].at if line == "stock" else line_at(line)
            out.append({"party": word(party), "kind": self.kind_of(party),
                        "owes": [{"line": line, "amount": str(row.owes[line]), "came": str(row.came[line])} for line in sorted(row.owes, key=order) if row.owes[line]], "rest": str(row.rest()),
                        "unpaid": [{"line": CHART[at].line, "place": word(place), "purpose": word(purpose), "amount": str(amount), "fair": str(fair)}
                                   for (at, place, purpose), (amount, fair) in sorted(unpaid.items())],
                        "paidIn": str(row.paid), "paidInMoney": str(row.money), "paidAbove": str(row.above), "paidAboveMoney": str(row.soon), **followed(row.trail)})
        return out

    def drawn(self, owed, amount):
        out = collections.Counter()
        for c, part in owed:
            out[self.thing_of(c)] += min(part, amount)
            amount -= min(part, amount)
        return out

    def in_things(self, cells, amount):
        out = {}
        for c in cells:
            thing = self.thing_of(c)
            if thing not in out and min(self.held(thing), amount) > 0:
                out[thing] = min(self.held(thing), amount)
                amount -= out[thing]
        return out

    def give(self, d, verdict, amount, takes):
        d.push(verdict, -amount, 0)
        for thing, part in takes.items():
            d.take(verdict, thing, part)

    def may_never_come(self, d, row):
        for r in row.rests:
            self.give(d, "solvent", r.amount, self.in_things(r.cells, r.amount))
            d.touch(line_at(r.line), r.amount)
            d.saw(*r.entries)
        for x in row.losses:
            for v in self.orders(x.purpose) if x.whole else self.steady(x.purpose, x.place):
                self.give(d, v, x.fair, self.drawn(x.owed, x.fair))
            if not x.whole:
                for v in ["earned", *(["repeats"] if self.now.repeats(x.line) else [])]:
                    self.give(d, v, x.amount, self.drawn(x.owed, x.amount))
                d.touch(x.line, x.fair if d.kind == "unknown-party" else x.amount)

    def may_go_back(self, d, row):
        d.push("solvent", -row.paid - row.above, 0)
        d.push("pays-debts", -row.money - row.soon, 0)
        d.touch(line_at("contributed"), row.paid)
        d.touch(line_at("borrowings"), row.paid + row.above)
        d.saw(*row.late)
