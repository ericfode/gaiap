"""Follows every open amount from entry to entry, to know since when each part of it waits and which record last spoke for it."""
import collections

FAR = 30 * 86_400_000
RECORDS = ("observed", "agreed", "unexplained")


class Part:
    def __init__(self, entry, amount, seen, start=None):
        self.entry, self.amount, self.seen = entry, amount, seen
        self.start = entry.effective if start is None else start

    def fresh(self):
        return self.start == self.entry.effective


class PaidBack:
    def __init__(self, entry, start, amount):
        self.entry, self.start, self.amount = entry, start, amount

    def fits(self, loan, limit):
        return self.start < loan.entry.effective and abs(loan.entry.effective - self.entry.effective) <= limit


class Loan:
    def __init__(self, entry, cell, amount):
        self.entry, self.cell, self.amount = entry, cell, amount


def later(*times):
    return max((t for t in times if t is not None), default=None)


class Waiting:
    def __init__(self, entries, kind, code, solid, end, limit, order):
        self.kind, self.code, self.solid, self.end, self.limit, self.order = kind, code, solid, end, limit, order
        self.loans, self.returns = collections.defaultdict(list), collections.defaultdict(list)
        self.parts = collections.defaultdict(list)
        self.level, self.due_at = collections.Counter(), collections.Counter()
        self.touched, self.vouched, self.settled = {}, {}, collections.Counter()
        for e in entries:
            self.follow(e)

    def is_claim(self, c):
        return self.kind(c) in ("owed-to-us", "claimed") or self.code(c) == "held:away"

    def is_record(self, e):
        return bool(e.evidence) and any(m.basis in RECORDS and self.code(m.a) != self.code(m.b) for m in e.moves)

    def follow(self, e):
        when = e.effective if self.is_record(e) else None
        change = collections.Counter()
        for m in e.moves:
            for c, delta in ((m.a, -m.amount), (m.b, m.amount)):
                self.level[c] += delta
                if self.code(c) == "memo:due":
                    self.due_at[(c.lot, c.party)] += delta
            if self.kind(m.a) and self.kind(m.a) == self.kind(m.b):
                self.carry(m.a, m.b, m.amount, e, when)
            else:
                change[m.a] -= m.amount
                change[m.b] += m.amount
        dealt = self.dealt(e)
        for c, delta in change.items():
            if self.kind(c):
                gone = self.add(c, delta, e, when)
                if self.end - e.effective <= self.limit:
                    self.settle(c.party, -dealt[c], gone)
                lent = dealt[c] if self.code(c) == "asset:lent" and c.party else 0
                if lent > 0:
                    self.loans[c.party].append(Loan(e, c, lent))
                elif lent < 0 and not e.corrects:
                    self.paid_back(c, e, -lent, gone)
        for party in {c.party for m in e.moves for c in (m.a, m.b) if self.code(c) == "asset:lent"}:
            self.renew(party)
        if when is not None:
            self.vouch(e, when)

    def dealt(self, e):
        out = collections.Counter()
        for m in e.moves:
            for c, other, delta in ((m.a, m.b, -m.amount), (m.b, m.a, m.amount)):
                if self.kind(c) == "owed-to-us" and self.solid(other):
                    out[c] += delta
        return out

    def settle(self, party, amount, gone):
        for p in gone:
            size = min(p.amount, amount)
            if size > 0:
                self.settled[p.entry.id, party] += size
                amount -= size

    def paid_back(self, c, e, amount, gone):
        for p in gone:
            size = min(p.amount, amount)
            if size > 0:
                self.returns[c.party].append(PaidBack(e, self.since(c, p.entry, p.seen) or p.start, size))
                amount -= size

    def renew(self, party):
        for old in sorted(self.returns[party], key=lambda r: (r.entry.key(), r.start)):
            for new in sorted((x for x in self.loans[party] if old.fits(x, self.limit)), key=lambda x: (x.entry.key(), self.order(x.cell))):
                part = next((p for p in self.parts[new.cell] if p.entry is new.entry and p.fresh()), None)
                size = min(old.amount, new.amount, part.amount) if part else 0
                if size > 0:
                    old.amount, new.amount, part.amount = old.amount - size, new.amount - size, part.amount - size
                    self.keep(new.cell, new.entry, size, part.seen if (part.seen or 0) > new.entry.effective else None, old.start)
        for pile in (self.loans, self.returns):
            pile[party] = [x for x in pile[party] if x.amount > 0]

    def remove(self, c, amount):
        gone, sign = [], 1 if amount > 0 else -1
        left = abs(amount)
        while left and self.parts[c] and self.parts[c][0].amount * sign < 0:
            oldest = self.parts[c][0]
            size = min(abs(oldest.amount), left)
            gone.append(Part(oldest.entry, -sign * size, oldest.seen, oldest.start))
            oldest.amount += sign * size
            left -= size
            if not oldest.amount:
                self.parts[c].pop(0)
        return gone, sign * left

    def add(self, c, amount, entry, seen, start=None):
        gone, left = self.remove(c, amount)
        if left:
            self.keep(c, entry, left, seen, entry.effective if start is None else start)
        return gone

    def keep(self, c, entry, amount, seen, start):
        same = next((p for p in self.parts[c] if p.entry is entry and p.start == start), None)
        if same:
            same.amount += amount
            same.seen = later(same.seen, seen)
        else:
            self.parts[c].append(Part(entry, amount, seen, start))
        self.parts[c] = sorted((p for p in self.parts[c] if p.amount), key=lambda p: (p.start, p.entry.key()))

    def carry(self, a, b, amount, entry, when):
        source, target, sign = (a, b, 1) if self.parts[a] and self.parts[a][0].amount > 0 else (b, a, -1)
        spoken = later(self.word_on(source), None if self.is_claim(a) and self.is_claim(b) else when)
        gone, left = self.remove(source, -sign * amount)
        for p in gone:
            if self.code(target) == "asset:lent" and p.amount > 0 and p.fresh():
                self.loans[target.party].append(Loan(p.entry, target, p.amount))
            self.add(target, p.amount, p.entry, later(p.seen, spoken), p.start)
        if left:
            self.add(source, left, entry, when)
            self.add(target, -left, entry, when)

    def word_on(self, c):
        return (self.vouched if self.is_claim(c) else self.touched).get(c.lot) if c.lot else None

    def due(self, c):
        if not c.lot:
            return None
        agreed = {party: time for (lot, party), time in self.due_at.items() if lot == c.lot and time > 0}
        return agreed.get(c.party) or min(agreed.values(), default=None)

    def vouch(self, e, when):
        change = collections.defaultdict(collections.Counter)
        for m in e.moves:
            for c, delta in ((m.a, -m.amount), (m.b, m.amount)):
                if c.lot:
                    change[c.lot][c] += delta
        for lot, deltas in change.items():
            self.touched[lot] = when
            claims = [c for c in self.level if c.lot == lot and self.is_claim(c)]
            if any(deltas[c] > 0 for c in claims):
                continue
            lowered = [c for c in claims if deltas[c] < 0]
            unpaid = [c for c in claims if self.level[c] > 0 and (c in lowered or (self.due(c) or 0) <= when)]
            if not lowered or not unpaid:
                self.vouched[lot] = when

    def since(self, c, entry, seen):
        spoken = later(seen, self.word_on(c))
        return spoken if spoken is not None and spoken >= entry.effective else None


def runs_from(booked, spoken, due):
    start = booked if spoken is None else spoken
    return start if due is None else min(due, start + FAR)
