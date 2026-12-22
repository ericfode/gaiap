"""The second close on counts: which things somebody looked at, one pile or one lot at a time"""

import collections
import functools

from close_reference import ASIDE, FREE, RIGHTS, SERVES, WORKS, Count, Entry, ends, good, is_cash, is_contract, of, real, share, sort_key, word

NAMES = ("free", "set-aside", "in-service", "in-work", "right")
SHELVED = {"asset:cash": FREE, "held:free": FREE, "held:service": SERVES}
STRANGE = ("in:found", "out:missing", "equity:unidentified")


def under(cell, *names):
    return any((cell.account + ":").startswith(f"{name}:") for name in names)


def in_job(cell):
    return of(cell).code == "held:job"


def is_work(cell):
    return in_job(cell) and real(cell) or under(cell, "memo:open:job", "memo:open:build")


def is_mark(cell):
    return of(cell).code in ("memo:counted", "memo:unknown")


def called(cell):
    return cell.unit if cell.unit != "count" else f"item:{cell.item}" if cell.item else "cr"


class Lot:
    def __init__(self, kept, cells, bound):
        self.kept, self.cells = kept, cells
        at = lambda test: [c for c in cells if test(c)]
        priced = (lambda c: of(c).code == "asset:right") if kept == RIGHTS else (lambda c: of(c).line == "work-in-progress" or under(c, "asset:plant:building"))
        self.standing = at(lambda c: priced(c) or kept == WORKS and is_work(c))
        self.costs = at(lambda c: priced(c) or kept == WORKS and c in bound)
        self.goods = at(in_job)
        self.products = at(lambda c: under(c, "memo:open:product"))
        self.said = at(lambda c: of(c).code == "memo:counted" and c.unit != "count")
        self.name = cells[0].lot
        self.place = min((c.place for c in self.standing if c.place), default="")

    def stands(self, level):
        return any(level[c] for c in self.standing)

    def inside(self, level, unit):
        return sum(level[c] for c in self.goods if c.unit == unit)

    def shown(self, level, unit):
        told, inside = sum(level[c] for c in self.said if c.unit == unit), self.inside(level, unit)
        if inside > 0:
            return told >= inside
        if told > 0:
            return True
        if any(c.unit == unit for c in self.products):
            return any(level[c] > 0 for c in self.products)
        return self.stands(level) if self.kept == RIGHTS else None


class Counting:
    def tells(self, e, marks, anytime=False):
        read = any(c in marks and of(c).code == "memo:counted" for m in e.moves if m.basis != "asserted" for c in (m.a, m.b))
        return read and self.recorded(e, anytime)

    def fails(self, e, marks):
        counted = any(c in marks and of(c).code == "memo:counted" for m in e.moves for c in (m.a, m.b))
        said = counted and not self.recorded(e) or any(c in marks and of(c).code == "memo:counted" for m in e.moves if m.basis == "asserted" for c in (m.a, m.b))
        return said or any(m.b in marks and of(m.b).code == "memo:unknown" for m in e.moves)

    @functools.lru_cache(None)
    def lots(self):
        own, on_shelf = {}, {(good(c.unit)[0], c.lot) for c in self.book.cells if of(c).element == "held" and real(c) and not in_job(c) and of(c).code != "held:service" and self.now.last[c]}
        bound = {c for c in self.book.cells if of(c).line == "stock" and (c.item, c.lot) not in on_shelf}
        home = lambda c, kept: (c.lot, "" if c.lot else c.place, kept)
        for c in self.book.cells:
            if of(c).code == "asset:right" or in_job(c) or is_work(c):
                own[home(c, RIGHTS if of(c).code == "asset:right" else WORKS)] = []
        for c in self.book.cells:
            for kept in (WORKS, RIGHTS):
                if home(c, kept) in own and (c.lot or not is_mark(c)):
                    own[home(c, kept)].append(c)
        found = [Lot(kept, cells, bound) for (_, _, kept), cells in own.items()]
        return {("count", lot.place, lot.name, lot.kept): lot for lot in found}

    @functools.lru_cache(None)
    def spots(self):
        kept = collections.defaultdict(lambda: ([], []))
        for c in self.book.cells:
            if is_cash(c) or of(c).element == "held" and real(c) and not in_job(c):
                kept[c.unit, c.place, c.lot, SHELVED.get(of(c).code, ASIDE)][0].append(c)
        plain, names = set(kept), {lot.name for lot in self.lots().values()} - {""}
        for key, lot in self.lots().items():
            kept[key] = lot.standing, [c for c in lot.cells if is_mark(c)]
        for c in filter(is_mark, self.book.cells):
            homes = [home for home in ((called(c), c.place, c.lot, state) for state in (FREE, SERVES, ASIDE)) if home in plain]
            if homes or c.lot not in names:
                kept[(homes or [(called(c), c.place, c.lot, ASIDE if c.lot else FREE)])[0]][1].append(c)
        return dict(sorted(kept.items()))

    @functools.lru_cache(None)
    def timeline(self):
        return sorted(self.now.all + self.now.later, key=Entry.key)

    def level(self, wanted, until):
        out = collections.Counter()
        for e in self.timeline():
            if until(e):
                for m in e.moves:
                    for c, d in ends(m):
                        out[c] += d if c in wanted else 0
        return out

    @functools.lru_cache(None)
    def looked(self, key):
        return self.looked_into(key) if key in self.lots() else self.looked_at(key)

    def looked_into(self, key):
        lot, marks, out, gone = self.lots()[key], self.spots()[key][1], [], 0
        cells = set(lot.cells)
        for time in sorted({e.effective for e in self.timeline() if self.tells(e, marks)}):
            now = [e for e in self.timeline() if e.effective == time]
            first = next(e for e in now if self.tells(e, marks))
            level = self.level(cells, lambda e: e.effective <= time)
            stood = lot.stands(self.level(cells, lambda e: e.key() < first.key()))
            says = [said for said in (lot.shown(level, called(c)) for e in now for m in e.moves for c in (m.a, m.b) if c in marks) if said is not None]
            if says:
                last = [e for e in now if self.tells(e, marks)][-1]
                out.append((Count(last, time, int(any(says)), stood - gone, int(lot.stands(level))), int(stood)))
                gone += lot.stands(level) - stood if time > self.now.end else 0
        return out

    def looked_at(self, key):
        now, (cells, marks) = self.now, self.spots()[key]
        line, job = self.timeline(), self.lots().get(next((home for home in self.lots() if home[2:] == (key[2], WORKS) and key[2]), None))
        tells = lambda e: self.tells(e, marks)
        level = lambda upto, wanted: sum(d for e in line if e.effective <= upto for m in e.moves for c, d in ends(m) if c in wanted)
        said = [c for c in marks if of(c).code == "memo:counted" and c.unit != "count"]
        inside = [c for c in job.goods if c.unit == key[0]] if job else []
        out = []
        for time in sorted({e.effective for e in line if tells(e)}):
            settled = lambda start: sum(d for e in line if start < e.effective <= time for m in e.moves for (c, d), other in zip(ends(m), (m.b, m.a))
                                        if c in cells and (tells(e) or of(other).code in STRANGE))
            books, alone = level(time, cells), settled(time - 1)
            seen = max(level(time, said) - level(time, inside), 0)
            out.append((Count([e for e in line if e.effective == time and tells(e)][-1], time, seen, books - (settled(now.end) if time > now.end else alone), books), books - alone))
        return out

    @functools.lru_cache(None)
    def count_of(self, key):
        now, (cells, marks), whole = self.now, self.spots()[key], self.lots().get(key)
        counts = [count for count, _ in self.looked(key)]
        before = next((c for c in reversed(counts) if c.time <= now.end), None)
        after = next((c for c in counts if c.time > now.end), None)
        last = min((c for c in (before, after) if c), key=lambda c: abs(c.time - now.end), default=None)
        late = next((e for e in reversed(now.hidden) if e.effective is not None and e.effective <= now.end and self.tells(e, marks, True)), None)
        failed = next((e for e in reversed(now.all) if self.fails(e, marks)), None)
        if whole:
            return last, late, failed, int(whole.stands(now.last)), 0
        turned = lambda entries: [d for e in entries for m in e.moves for c, d in ends(m) if c in cells]
        if last and last.time > now.end:
            more = -sum(min(d, 0) for d in turned(e for e in now.later if e.effective <= last.time))
        else:
            more = sum(max(d, 0) for d in turned(e for e in now.all if last is None or e.effective > last.time))
        return last, late, failed, sum(now.last[c] for c in cells), more

    @functools.lru_cache(None)
    def strays(self):
        return {count.entry.id for key in self.spots() for count, books in self.looked(key) if count.time > self.now.end and count.seen != books}

    def state(self, key):
        last, late, failed, closing, gained = self.count_of(key)
        if last is None:
            return "late" if late else "missing"
        if last.seen != last.after:
            return "open"
        if abs(self.now.end - last.time) > self.fresh:
            return "late" if late else "stale"
        return "agrees" if last.seen == last.before else "differs"

    def tellable(self, key):
        last, lot = self.count_of(key)[0], self.lots().get(key)
        if lot is None:
            return any(self.count_of(key)[:4])
        return self.stake(key) != 0 or sum(self.now.last[c] for c in lot.goods if real(c)) != 0 or last is not None and not last.seen == last.before == last.after

    def reported(self):
        return [key for key in self.spots() if self.tellable(key)]

    @functools.lru_cache(None)
    def errands(self):
        out = {}
        for c in self.book.cells:
            if is_contract(c) and c.purpose:
                out[c.lot] = min(out.get(c.lot, c.purpose), c.purpose)
        return out

    def lot_owner(self, lot):
        return (self.errands().get(lot) or self.origin(self.now).owners.get(lot, "")) if lot else ""

    def spot_of(self, c):
        if in_job(c):
            return next((key for key, lot in self.lots().items() if lot.kept == WORKS and c in lot.cells), None)
        return next((key for key, (cells, _) in self.spots().items() if c in cells), None) if is_cash(c) or of(c).element == "held" and real(c) else None

    def counted_since(self, c, time):
        key = self.spot_of(c)
        return key is not None and self.count_of(key)[0] is not None and self.count_of(key)[0].time >= time

    def counted_early(self, c, time, limit):
        key = self.spot_of(c)
        return key is not None and any(time <= count.time <= limit and count.seen >= count.before for count, _ in self.looked(key))

    def brief(self, key):
        last = self.count_of(key)[0] if key in self.spots() else None
        if last is None:
            return {"counted": None, "countedMs": None, "difference": None}
        return {"counted": str(last.seen), "countedMs": str(last.time), "difference": str(last.seen - last.before)}

    def counts(self):
        out = []
        for key in self.reported():
            unit, place, lot, tied = key
            last, late, failed, closing, _ = self.count_of(key)
            told = last.entry if last else late or failed
            out.append({"unit": unit, "place": word(place), "lot": word(lot), "kept": NAMES[tied], "books": str(closing), "cost": str(self.stake(key)), **self.brief(key),
                        "ageMs": str(abs(self.now.end - last.time)) if last else None, "unbooked": str(last.seen - last.after) if last else None,
                        "since": str(closing - last.after) if last else None, "state": self.state(key), "entries": [told.id] if told else []})
        return out

    def stake(self, key):
        closing, lot = self.count_of(key)[3], self.lots().get(key)
        return closing if key[0] == "cr" else sum(self.now.last[c] for c in lot.costs) if lot else self.worth_of(key, closing)

    def missing_from(self, key, units):
        (unit, place, name, kept), item, lot = key, key[0][5:], self.lots().get(key)
        if lot:
            parts = collections.Counter()
            for c in lot.costs:
                parts[self.thing_of(c)] += self.now.last[c]
            return [(thing, max(amount, 0)) for thing, amount in parts.items()]
        if unit == "cr" and kept != ASIDE:
            return [(self.thing("cash", "", place, name, ""), units)]
        if unit == "cr":
            out = []
            for c in sorted(self.spots()[key][0], key=sort_key):
                out.append((self.thing_of(c), min(max(self.now.last[c], 0), units)))
                units -= out[-1][1]
            return out
        own = self.thing("plant", item, place, name, "") if kept == SERVES else self.thing("stock", *self.stands(item, place, name), "")
        return [(own, share(self.held(own), units, self.count_of(key)[3]) if kept == SERVES else self.cost_of(item, place, name, units))]

    def worth_of(self, key, units):
        return sum(amount for _, amount in self.missing_from(key, units))
