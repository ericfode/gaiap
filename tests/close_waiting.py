"""Follows every open amount from entry to entry, to know since when each part of it waits and which record last spoke for it."""
import collections

FAR = 30 * 86_400_000
RECORDS = ("observed", "agreed", "unexplained")


class Part:
    def __init__(self, entry, amount, seen):
        self.entry, self.amount, self.seen = entry, amount, seen


def later(*times):
    return max((t for t in times if t is not None), default=None)


class Waiting:
    def __init__(self, entries, kind, code):
        self.kind, self.code = kind, code
        self.parts = collections.defaultdict(list)
        self.level, self.due_at = collections.Counter(), collections.Counter()
        self.touched, self.vouched = {}, {}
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
        for c, delta in change.items():
            if self.kind(c):
                self.add(c, delta, e, when)
        if when is not None:
            self.vouch(e, when)

    def remove(self, c, amount):
        gone, sign = [], 1 if amount > 0 else -1
        left = abs(amount)
        while left and self.parts[c] and self.parts[c][0].amount * sign < 0:
            oldest = self.parts[c][0]
            size = min(abs(oldest.amount), left)
            gone.append(Part(oldest.entry, -sign * size, oldest.seen))
            oldest.amount += sign * size
            left -= size
            if not oldest.amount:
                self.parts[c].pop(0)
        return gone, sign * left

    def add(self, c, amount, entry, seen):
        _, left = self.remove(c, amount)
        if not left:
            return
        same = next((p for p in self.parts[c] if p.entry is entry), None)
        if same:
            same.amount += left
            same.seen = later(same.seen, seen)
        else:
            self.parts[c].append(Part(entry, left, seen))
            self.parts[c].sort(key=lambda p: p.entry.key())

    def carry(self, a, b, amount, entry, when):
        source, target, sign = (a, b, 1) if self.parts[a] and self.parts[a][0].amount > 0 else (b, a, -1)
        spoken = later(self.word_on(source), None if self.is_claim(a) and self.is_claim(b) else when)
        gone, left = self.remove(source, -sign * amount)
        for p in gone:
            self.add(target, p.amount, p.entry, later(p.seen, spoken))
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
