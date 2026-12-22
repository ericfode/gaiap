"""The judging half of the second close: verdicts, doubts, notes, checks and status, written from docs/statement.md"""

import collections
import functools
import itertools

from close_aims import Aiming, Part
from close_deals import Deals
from close_dear import Dearly
from close_late import Lately
from close_listed import Listed
from close_lists import Lists, about
from close_origins import Owning
from close_trust import Trusting
from close_reference import (ACTS, ASIDE, BASES, BY_CODE, CHART, KINDS, MONEY, NEEDS, SERVES, Close, big, earning, ends, first, good, head, is_cash, is_contract, is_open, line_at, natural, of, netted, pair, real,
                             share, sort_key, weak_parts, word)

BASICS = ("earned", "repeats", "without-friends", "solvent", "pays-debts")
ASKS = {"earned": "Did the period add to net assets?", "repeats": "Would it without the one-time items?",
        "without-friends": "Would it without the deals with related parties?", "solvent": "Are the assets worth at least the debts?",
        "pays-debts": "Does free cash cover every debt?", "pays:purpose": "Does this purpose bring back what it uses?",
        "pays:place": "Does this place bring back what it uses?", "reached": "Is the goal reached?", "in-stock": "Is any of this supply left?"}
ORDER = tuple(NEEDS)
CERTAIN = ("price-not-tested", "paid-in-lately", "no-purpose")
AFTER = ("asset-lost", "loan-repaid", "came-back", "went-back", "counted-otherwise", "other")
SECTIONS = ("position", "performance", "cash", "funds", "equity", "resources", "custody", "values", "rates", "jobs", "outcomes", "purposes", "places", "parties", "friends", "trust", "dear", "favors", "members", "effort", "hours",
            "instruments", "open", "ageing", "counts", "public")
EVERYTHING = ("rules", "result", "liquidity", *SECTIONS, "outsiders", "verdicts", "late", "doubts", "things", "lists", "notes", "trial")
TRADES = {"in:bought": "bought", "out:sold": "sold", "in:given": "received", "out:given": "given"}
SOFT = {"estimated": "the method behind the estimate", "asserted": "a game record in place of the statement", "unexplained": "the cause", "no-evidence": "a record for each entry"}
IDENTITIES = ("every-entry-balances", "every-move-counted-once", "books-stay-apart", "assets-equal-claims", "position-equals-detail", "performance-equals-detail",
              "cash-flows-equal-detail", "basis-equals-line", "result-equals-performance", "cash-flow-explains-cash", "funds-roll-forward", "result-explains-net-assets",
              "items-roll-forward", "own-transfers-cancel", "stock-cost-equals-line", "goods-results-equal-lines", "trial-balances", "lines-equal-trial", "cuts-sum-to-result",
              "open-items-equal-unidentified", "opening-equals-prior-closing", "corrections-explain-the-prior", "contracts-equal-lines", "custody-rolls-forward",
              "effort-sums-to-zero", "counts-face-the-books", "lowest-is-lowest", "what-came-in-ended-or-is-held", "verdicts-match-statement", "listed-entries-match-counts", "weak-parts-equal-their-notes",
              "parts-add-up-to-their-parents", "payers-equal-detail", "ages-fit-the-period", "doubts-explain-verdicts", "small-doubts-turn-nothing", "members-equal-lines",
              "outcomes-face-their-goals", "cases-fit-their-purposes", "prices-face-the-stock", "friends-face-the-price", "trust-faces-the-books", "dear-things-face-their-cost", "unpriced-cost-is-the-ask", "prior-columns-add-up", "notes-equal-lines", "lists-cover-the-notes", "late-receipts-repeat", "public-totals-equal-lines", "losses-follow-their-goods")


def plus(a, b):
    return None if a is None or b is None else a + b


class Verdict:
    def __init__(self, name, unit, value, subject=None, bar=0, strict=True, blind=False, friendly=0, span="period", elsewhere=0, aim=None, runs=False):
        self.name, self.unit, self.value, self.subject, self.bar, self.strict, self.blind = name, unit, value, subject, bar, strict, blind
        self.friendly, self.span, self.elsewhere, self.aim, self.runs = friendly, span, elsewhere, aim, runs
        self.parts, self.spare, self.alone = [], 0, False

    def friends(self):
        above = self.aim.fromFriends if self.aim else 0
        return Part(plus(None if self.friendly is None else -self.friendly, -self.elsewhere), 0, above, loud=False)

    def total(self, side, parts, spare=0):
        low = functools.reduce(plus, (part.low if side == "low" else part.high for part in parts), spare if side == "low" else 0)
        return max(low, min(0, -self.value)) if low is not None and self.name.startswith("in-stock:") else low

    def answer(self, side="low", parts=(), spare=0):
        if self.blind:
            return "unknown"
        if self.aim:
            return self.aim.word(self.value, side, parts, spare)
        shift = self.total(side, parts, spare)
        if shift is None:
            return "no" if side == "low" else "yes"
        value = self.value + shift
        return "yes" if value > self.bar or value == self.bar and not self.strict else "even" if value == self.bar else "unfinished" if self.runs else "no"

    def leans(self):
        return self.answer("low", [self.friends()]) != self.answer()

    def turned(self, parts, spare=0):
        base = [] if self.leans() else [self.friends()]
        return {self.answer("low", [*parts, *base], spare), self.answer("high", parts)} != {self.answer()}

    def show(self):
        parts = self.name.split(":")
        kind = ":".join(parts[:2]) if parts[0] == "pays" else parts[0]
        worst = plus(self.total("low", self.parts, self.spare), self.friends().low)
        return {"id": self.name, "asks": ASKS[kind], "subject": self.subject, "unit": self.unit, "span": self.span, "value": str(self.value), "friendly": big(self.friendly), "elsewhere": str(self.elsewhere),
                "low": big(plus(self.value, worst)), "high": big(plus(self.value, self.total("high", self.parts))), "bar": str(self.bar), "answer": self.answer(),
                "atLow": self.answer("low", [*self.parts, self.friends()], self.spare), "atHigh": self.answer("high", self.parts),
                "firm": not self.blind and not self.alone and not self.leans() and not self.turned(self.parts, self.spare), "doubts": str(len(self.parts))}


class Doubt:
    def __init__(self, kind, unit="cr", amount=0, **about):
        self.kind, self.unit, self.amount = kind, unit, amount
        self.about = {k: about.get(k, "") for k in ("place", "item", "lot", "purpose", "party")}
        self.shifts, self.lines, self.inputs, self.entries, self.takes = {}, {}, collections.Counter(), [], collections.defaultdict(collections.Counter)
        self.sales, self.stuck, self.wakes = collections.defaultdict(lambda: [0, 0]), collections.Counter(), {}
        self.turns, self.over, self.joint, self.large, self.earlier = [], [], False, False, False

    def push(self, verdict, low, high):
        if low != 0 or high != 0:
            had = self.shifts.get(verdict, (0, 0))
            self.shifts[verdict] = (plus(had[0], low), plus(had[1], high))

    def sell(self, verdict, fewer, more):
        self.sales[verdict][0] += fewer
        self.sales[verdict][1] += more

    def wake(self, verdict, hours):
        self.wakes[verdict] = "hours" if hours or self.wakes.get(verdict) == "hours" else "work"

    def moved(self):
        return {v for v, s in self.shifts.items() if s != (0, 0)} | {v for v, s in self.sales.items() if s != [0, 0]} | {v for v, s in self.stuck.items() if s} | set(self.wakes)

    def part(self, verdict):
        return Part(*self.shifts.get(verdict, (0, 0)), *self.sales.get(verdict, (0, 0)), self.stuck[verdict], self.wakes.get(verdict), self.kind != "no-purpose")

    def take(self, verdict, thing, amount):
        if amount > 0:
            self.takes[verdict][thing] += amount

    def lose(self, verdicts, thing, amount):
        for v in verdicts:
            self.push(v, -amount, 0)
            self.take(v, thing, amount)

    def touch(self, at, amount):
        if amount != 0:
            self.lines[at] = plus(self.lines.get(at, 0), None if amount is None else abs(amount))

    def saw(self, *entries):
        self.entries = sorted({e.id: e for e in [*self.entries, *entries]}.values(), key=lambda e: e.key())


class Judged(Aiming, Owning, Lists, Lately, Dearly, Trusting, Deals, Close):
    def __init__(self, journal, policy):
        super().__init__(journal, policy)
        self.board = self.build_board()
        self.found = self.gather()

    def pays(self, verdict):
        return verdict in self.board and self.board[verdict].aim is not None

    def weigh(self, posts):
        out = collections.Counter()
        for cell, delta, during, friendly, owner in posts:
            c = of(cell)
            if owner is not None:
                for name in self.up("purpose", owner):
                    out[f"pays:purpose:{name}"] -= delta if during or self.lives(name) else 0
                continue
            if earning(cell):
                for name in self.up("purpose", cell.purpose):
                    out[f"pays:purpose:{name}"] -= delta if during or self.lives(name) else 0
            if earning(cell) and during:
                out["earned"] -= delta
                out["repeats"] -= delta if self.now.repeats(head(cell)) else 0
                out["without-friends"] -= 0 if friendly else delta
                for name in self.up("place", cell.place):
                    out[f"pays:place:{name}"] -= delta
            if c.element in ("asset", "liability"):
                out["solvent"] += delta
            if c.line == "cash" or c.element == "liability":
                out["pays-debts"] += delta
            if c.code == "held:free" and real(cell):
                out[self.shelf(good(cell.unit)[0], cell.place)] += delta
            if c.code == "outcome:achieved":
                for name in self.up("purpose", cell.purpose):
                    out[f"reached:{name}:{cell.unit[7:]}"] += delta if during or not self.standing(name) else 0
        return out

    def shelf(self, item, place):
        return f"in-stock:{item}:{place}" if place else f"in-stock:{item}"

    def posts_of(self, entries):
        return [touch for e in entries for touch in self.touches(e)]

    def build_board(self):
        now, value = self.now, self.weigh(self.posts_of(self.now.all))
        favors, endless = self.favor(now)
        value["without-friends"] -= favors + self.stays(now)
        board = [Verdict(name, "cr", value[name], strict=name not in ("solvent", "pays-debts"), friendly=None if endless and name == "without-friends" else 0,
                         span="end" if name in ("solvent", "pays-debts") else "period") for name in BASICS]
        cuts = {axis: {p["id"]: p for p in self.parts(axis) if p["known"]} for axis in ("purpose", "place")}
        for name, part in cuts["purpose"].items():
            if part["known"]["aim"] == "earn":
                whole = self.lives(name)
                board.append(Verdict(f"pays:purpose:{name}", "cr", value[f"pays:purpose:{name}"], name, strict=False, aim=self.aim_of(name),
                                     friendly=self.leaning("purpose", name, whole), span="start" if whole else "period", elsewhere=self.elsewhere(name, whole)))
        for name, part in cuts["place"].items():
            if part["revenue"]:
                board.append(Verdict(f"pays:place:{name}", "cr", value[f"pays:place:{name}"], name, strict=False, friendly=self.leaning("place", name)))
        for (name, metric), g in self.goals().items():
            if g["goal"] is not None and (g["recorded"] or g["told"]):
                key = f"reached:{name}:{metric}"
                board.append(Verdict(key, f"metric:{metric}", value[key], name, bar=g["goal"], strict=False, blind=g["late"], span=g["row"]["span"], runs=self.runs(name)))
        supplies = {key for key in self.piles() if key[0] and self.usage(*key) == "supply"}
        for u in self.p.get("uses", []):
            item, place = u["item"], u.get("place") or ""
            if self.usage(item, place) == "supply" and (place or not any(key[0] == item for key in supplies)):
                supplies.add((item, place))
        for item, place in sorted(supplies):
            board.append(Verdict(self.shelf(item, place), f"item:{item}", value[self.shelf(item, place)], word(place), bar=1, strict=False, span="end"))
        return {v.name: v for v in board}

    def named(self, purpose, place):
        return ["earned", "repeats", "without-friends"] + self.paying(purpose, place)

    def paying(self, purpose, place):
        return [f"pays:{axis}:{name}" for axis, start in (("purpose", purpose), ("place", place)) for name in self.up(axis, start) if name]

    def orders(self, purpose):
        return [f"pays:purpose:{name}" for name in self.up("purpose", purpose) if name and self.lives(name) and f"pays:purpose:{name}" in self.board]

    def steady(self, purpose, place):
        return [v for v in self.paying(purpose, place) if v not in self.orders(purpose)]

    def thing(self, line, item, place, lot, party):
        if line == "work-in-progress":
            return line, "", "" if lot else place, lot, ""
        return (line, item, "", "", "") if line == "stock" and self.wide else (line, item, place, lot, party)

    def stands(self, item, place, lot):
        return item, place, self.pool_of(self.now, item, place, lot)[2]

    def thing_of(self, cell):
        return self.thing(of(cell).line, cell.item, cell.place, cell.lot, cell.party)

    @functools.lru_cache(None)
    def held(self, thing):
        return max(0, sum(self.now.last[c] for c in self.book.cells if of(c).element == "asset" and self.thing_of(c) == thing))

    def twice(self, takes):
        return sum(max(0, amount - self.held(thing)) for thing, amount in takes.items())

    def undone(self, entry):
        left = collections.Counter()
        for e in self.chains[self.book.starts[entry.id]]:
            for m in e.moves:
                for c, d in ends(m):
                    left[c] += d
        return entry.corrects is None and not any(left.values())

    def twins(self):
        aimless = lambda cell: cell._replace(purpose="")
        shape = lambda e: (e.kind, e.corrects, {k: v for k, v in e.at.items() if k != "purpose"}, [m._replace(a=aimless(m.a), b=aimless(m.b)) for m in e.moves])
        seen = [e for e in self.now.all if not self.undone(e)]
        return [e for i, e in enumerate(seen) if any(set(e.evidence) & set(x.evidence) and shape(e) == shape(x) for x in seen[:i])]

    def gather(self):
        out = [*self.unidentified_doubts(), *self.count_doubts(), *self.weak_doubts(), *self.late_openings(), *self.stranger_doubts(), *self.friend_doubts(), *self.dear_doubts(), *self.trip_doubts(), *self.unpriced_doubts(), *self.price_doubts(), *self.untested_doubts(),
               *self.still_doubts(), *self.claim_doubts(), *self.nameless_doubts(Doubt), *self.late_doubts()]
        for d in out:
            for v, takes in d.takes.items():
                low, high = d.shifts.get(v, (0, 0))
                d.shifts[v] = (low if low is None else min(0, low + self.twice(takes)), high)
                d.takes[v] = {thing: min(amount, self.held(thing)) for thing, amount in takes.items()}
            d.shifts = {v: d.shifts.get(v, (0, 0)) for v in d.moved() if v in self.board}
        out = [d for d in out if d.kind == "round-trip" and not d.earlier or d.shifts or d.lines]
        for d in out:
            if d.kind in ("no-clock", "asserted", "no-evidence", "suspected-repeat"):
                d.amount = max(self.worth(d) or 0, *(amount or 0 for amount in d.lines.values()), 0)
            if d.kind == "unknown-party":
                d.amount = max([abs(x) for s in d.shifts.values() for x in s] + [*d.lines.values()], default=0)
        for name, v in self.board.items():
            mine = [d for d in out if name in d.shifts]
            v.parts, v.spare = self.reach(name, mine)
        self.judge(out)
        for name in {name for d in out for name in d.turns}:
            self.board[name].alone = True
        return out

    def taken(self, name, doubts):
        sums = collections.Counter()
        for d in doubts:
            sums.update(d.takes.get(name, {}))
        return sums

    def reach(self, name, doubts):
        return [d.part(name) for d in doubts], self.twice(self.taken(name, doubts))

    def shared(self):
        out = set()
        for name in self.board:
            sums = self.taken(name, [d for d in self.found if name in d.shifts])
            out |= {(name, thing) for thing, amount in sums.items() if amount > self.held(thing)}
        return out

    def things(self):
        names = ("line", "item", "place", "lot", "party")
        return [{"id": f"t{i + 1}", **{k: word(v) for k, v in zip(names, thing)}, "amount": str(self.held(thing))} for i, thing in enumerate(self.listed_things())]

    @functools.lru_cache(None)
    def listed_things(self):
        first = {}
        for c in sorted((c for c in self.book.cells if of(c).element == "asset"), key=sort_key):
            first.setdefault(self.thing_of(c), len(first))
        return sorted({thing for _, thing in self.shared()}, key=first.get)

    def worth(self, d):
        skipped = "without-friends" if d.kind == "unknown-party" else None
        sizes = [abs(x) if x is not None else None for v, s in d.shifts.items() if self.board[v].unit == "cr" and v != skipped for x in s]
        return None if None in sizes else max(sizes, default=0)

    def judge(self, doubts):
        above = lambda amount: amount is None or amount > self.limit
        sums, shares = {}, []
        for d in doubts:
            mine = {f"kind:{d.kind}": self.worth(d)}
            if d.about["party"]:
                mine[f"party:{d.about['party']}"] = self.worth(d)
            mine.update({f"line:{CHART[at].line}": amount for at, amount in sorted(d.lines.items())})
            shares.append({name: amount for name, amount in mine.items() if amount != 0 and d.kind not in CERTAIN})
            for name, amount in shares[-1].items():
                sums[name] = plus(sums.get(name, 0), amount)
        for d, mine in zip(doubts, shares):
            d.large, d.over = d.kind not in CERTAIN and above(self.worth(d)), [name for name in mine if above(sums[name])]
        for name, v in self.board.items():
            d_all = [d for d in doubts if name in d.shifts]
            for d in d_all:
                if v.turned([d.part(name)]):
                    d.turns.append(name)
            size = lambda d: float("inf") if None in d.shifts[name] else max(map(abs, d.shifts[name]))
            rest = sorted((d for d in d_all if name not in d.turns), key=lambda d: -size(d))
            total = lambda some: self.reach(name, some)
            while rest and v.turned(*total(rest)):
                need = next(n for n in range(1, len(rest) + 1) if v.turned(*total(rest[:n])))
                for d in rest[:need]:
                    d.joint = True
                rest = rest[need:]

    def unidentified_doubts(self):
        groups = {}
        for r in self.roots():
            place = r.open.place or r.end.place
            kind = "unidentified-receipt" if r.inward else "missing-goods" if of(r.end).line in ("stock", "plant") else "unidentified-payment"
            about = {"place": place, "item": r.open.item, "lot": r.open.lot, "purpose": r.entry.at["purpose"], "party": r.entry.at["party"]}
            rest = r.rest if r.inward else r.rest - min(r.rest, self.afterwards()[2][f"{r.entry.id}:{r.index}"])
            if not rest:
                continue
            d = groups.setdefault((ORDER.index(kind), *about.values()), Doubt(kind, **about))
            d.amount += rest
            d.touch(BY_CODE["equity:unidentified"].at, rest)
            d.saw(r.entry)
            income = (0, rest) if r.inward else (-rest, 0)
            claim = (-rest, 0) if r.inward else (0, rest)
            for v in self.named(about["purpose"], place) if r.entry.effective > self.now.start else self.orders(about["purpose"]):
                d.push(v, *income)
                d.sell(v, 0, income[1] if self.pays(v) else 0)
            aims = set(self.up("purpose", about["purpose"])) if about["purpose"] else set()
            if kind == "missing-goods":
                pot = self.origin(self.now).unknown[f"{r.entry.id}:{r.index}"]
                for name, part in self.paid_by(pot.share(rest)).items():
                    if name not in aims and (r.entry.effective > self.now.start or self.lives(name)):
                        d.push(f"pays:purpose:{name}", -part, 0)
                        d.stuck[f"pays:purpose:{name}"] += part
            elif not aims:
                for name in self.teams(self.who(r.entry, r.entry.moves[r.index]), r.entry.effective):
                    if r.entry.effective > self.now.start or self.lives(name):
                        d.push(f"pays:purpose:{name}", *income)
                        d.sell(f"pays:purpose:{name}", 0, income[1])
            d.push("solvent", *claim)
            if of(r.end).line == "cash":
                d.push("pays-debts", *claim)
        return [groups[k] for k in sorted(groups)]

    def worth_of(self, key, units):
        (unit, place, lot, kept), item = key, key[0][5:]
        return share(self.held(self.thing("plant", item, place, lot, "")), units, self.count_of(key)[3]) if kept == SERVES else self.cost_of(item, place, lot, units)

    def count_doubts(self):
        out = []
        for key in self.reported():
            unit, place, lot, tied = key
            last, _, _, closing, gained = self.count_of(key)
            state = self.state(key)
            if tied == ASIDE or state not in ("open", "missing", "late", "stale"):
                continue
            if state == "open":
                gap = last.seen - last.after
                low, high = min(gap, 0), max(gap, 0)
                d = Doubt("count-not-booked", unit, abs(gap), place=place, lot=lot)
            else:
                spread = (-closing, (last.seen if last else 0) + gained - closing)
                low, high = min(*spread, 0), max(*spread, 0)
                d = Doubt("stale-count" if last else "uncounted", unit, abs(closing), place=place, lot=lot)
            if last:
                d.saw(last.entry)
            touched = [*self.named("", place), "solvent"]
            if unit == "cr":
                d.touch(line_at("cash"), max(-low, high))
                touched.append("pays-debts")
            else:
                item = d.about["item"] = unit[5:]
                if tied != SERVES:
                    d.push(self.shelf(item, place), low, high)
                low, high = -self.worth_of(key, -low), 0
                d.touch(line_at("plant" if tied == SERVES else "stock"), low)
            thing = self.thing("cash", "", place, lot, "") if unit == "cr" else self.thing("plant", item, place, lot, "") if tied == SERVES else self.thing("stock", *self.stands(item, place, lot), "")
            for v in touched:
                d.push(v, low, high)
                d.take(v, thing, -low)
            self.blame(d, thing, -low)
            out.append(d)
        return out

    def blame(self, d, thing, amount):
        for name, part in self.blamed(thing, amount).items():
            if f"pays:purpose:{name}" in self.board:
                d.lose([f"pays:purpose:{name}"], thing, part)
                d.stuck[f"pays:purpose:{name}"] += part

    def effects(self, posts, sign):
        verdicts = {v: sign * d for v, d in self.weigh(posts).items() if v in self.board and d}
        lines = collections.Counter()
        for c, delta, _, _, owner in posts:
            if of(c).element in MONEY and owner is None:
                lines[head(c)] += delta
        return verdicts, {at: delta for at, delta in lines.items() if delta}

    def spread(self, d, truths, sign, entries, sales):
        ranges, most, takes = {}, {}, {}
        for posts, sold in zip(truths, sales):
            verdicts, lines = self.effects(posts, sign)
            lost = collections.Counter()
            for c, delta, _, _, owner in posts:
                if of(c).element == "asset" and owner is None:
                    lost[self.thing_of(c)] -= sign * delta
            for v in {*verdicts, *sold}:
                low, high = ranges.get(v, ((0, 0), (0, 0)))
                delta, price = verdicts.get(v, 0), sign * sold.get(v, 0)
                if delta < low[0] and v in ("solvent", "pays-debts"):
                    takes[v] = {thing: amount for thing, amount in lost.items() if v == "solvent" or thing[0] == "cash"}
                ranges[v] = min(low, (min(delta, 0), price)), max(high, (max(delta, 0), price))
            for at, delta in lines.items():
                most[at] = max(most.get(at, 0), abs(delta))
        for v, (low, high) in ranges.items():
            d.push(v, low[0], high[0])
            d.sell(v, max(-low[1], 0), max(high[1], 0))
        for at, amount in most.items():
            d.touch(at, amount)
        for v, things in takes.items():
            for thing, amount in things.items():
                d.take(v, thing, amount)
        d.saw(*entries)

    def changes(self, truths):
        return any(any(self.effects(posts, 1)) for posts in truths)

    def certain(self, e, m):
        own = lambda c: of(c).code in ("equity:opening", "in:opening")
        if not own(m.a) and not own(m.b):
            return False
        other = m.b if own(m.a) else m.a
        return of(other).element == "liability" and m.a == other or self.counted_since(other, e.effective)

    def weak_doubts(self):
        groups, twins = {}, {e.id for e in self.twins()}
        told = lambda m: m.basis == "asserted"
        for start, chain in self.chains.items():
            loose, links = [e for e in chain if e in self.now.loose], self.booked(start)
            posts = lambda entries, wanted: [touch for e in entries for touch in self.touches(e, lambda m: wanted(e, m))]
            whole, weak, partly = (lambda e, m: True), (lambda e, m: not self.certain(e, m)), (lambda e, m: told(m) and not self.certain(e, m))
            sure = self.proved(links)
            open_ones = [e for k, e in enumerate(links) if k >= sure or any(map(told, e.moves))]
            truths = [posts(links[k:], weak) for k in range(sure, len(links) + 1)]
            sold = [self.sold_by(links[k:], weak) for k in range(sure, len(links) + 1)]
            if self.left_over(links[:sure]):
                truths.insert(1, truths[0] + posts(links[:sure], partly))
                sold.insert(1, self.sold_by(links[:sure], partly, sold[0]))
            kind = "asserted" if any(told(m) for e in links for m in e.moves) else "no-evidence"
            named = self.verdicts_named(loose)
            for kind, entries, cases, sign, sales in (("no-clock", loose, [posts(loose, whole)], 1, [self.sold_by(loose, whole)]), (kind, open_ones, truths, -1, sold),
                                                      ("suspected-repeat", links if start in twins else [], [posts(links, whole)], -1, [self.sold_by(links, whole)])):
                if entries and (self.changes(cases) or kind == "no-clock" and named):
                    purpose = max(entries, key=lambda e: e.revision).at["purpose"]
                    d = groups.setdefault((ORDER.index(kind), purpose), Doubt(kind, purpose=purpose))
                    self.spread(d, cases, sign, entries, sales)
                    for v, hours in named.items() if kind == "no-clock" else ():
                        d.wake(v, hours)
        return [groups[k] for k in sorted(groups)]

    def sold_by(self, entries, wanted, beside=()):
        out = collections.Counter(beside)
        for e in entries:
            for v, price in self.sales_of(e, wanted).items():
                out[v] += price
        return out

    def verdicts_named(self, entries):
        out = {}
        for e in entries:
            for m in e.moves:
                for name in self.up("purpose", m.b.purpose or m.a.purpose or e.at["purpose"]):
                    if name and self.pays(f"pays:purpose:{name}"):
                        out[f"pays:purpose:{name}"] = out.get(f"pays:purpose:{name}", False) or of(m.b).element == "time"
        return out

    def left_over(self, links):
        left = collections.Counter()
        for e in links:
            for m in e.moves:
                for c, d in ends(m):
                    left[c] += d
        return any(left.values())

    def late_openings(self):
        groups, began = {}, min((e.effective for e in self.now.all), default=0)
        for start in self.chains:
            sums = collections.defaultdict(lambda: [0, 0, []])
            for e in self.booked(start):
                for m in e.moves:
                    for (c, d), other in zip(ends(m), (m.b, m.a)):
                        if is_cash(c) and of(other).code == "equity:opening" and (e.proven and m.basis != "asserted" or self.certain(e, m)):
                            sums[c][0] += d
                            if first(e.observed, e.effective) - began > self.fresh and not self.counted_early(c, e.effective, began + self.fresh):
                                sums[c][1] += d
                                sums[c][2].append(e)
            for c, (every, late, entries) in sums.items():
                amount, purpose = min(every, late), self.book.by_id[start].at["purpose"]
                if amount > 0:
                    d = groups.setdefault((c.place, purpose), Doubt("late-opening", place=c.place, purpose=purpose))
                    d.amount += amount
                    d.touch(head(c), amount)
                    during = any(first(e.observed, e.effective) > self.now.start for e in entries)
                    for v in self.named(purpose, c.place) if during else self.orders(purpose):
                        d.push(v, 0, amount)
                        d.sell(v, 0, amount if self.pays(v) else 0)
                    for v in ("solvent", "pays-debts") if of(c).line == "cash" else ("solvent",):
                        d.push(v, -amount, 0)
                    d.saw(*entries)
        return [groups[k] for k in sorted(groups)]

    def stranger_doubts(self):
        groups, lost = {}, collections.Counter()
        about = lambda party: groups.setdefault(party, Doubt("unknown-party", party=party))
        for deal in self.deals(self.now).values():
            mine = [e for e in deal if e in self.now.during]
            parties, worse = self.dealt(mine, "unknown"), sum(d for e in mine for m in e.moves for c, d in ends(m) if earning(c))
            if parties and worse and not self.friendly(deal[0]):
                lost[min(parties)] += worse
                about(min(parties)).saw(*mine)
        for (_, _, party, *_), deal in self.trades().items():
            stays = sum(bill[3] for bill in deal.bills if not self.friendly(self.book.by_id[bill[0]]))
            if stays and self.kind_of(party) == "unknown":
                lost[party] -= stays
                about(party).saw(*(e for e, *_ in deal.trail))
        for party, worse in lost.items():
            about(party).push("without-friends", min(worse, 0), max(worse, 0))
        for (_, at, party, _, place, purpose), deal in self.trades().items():
            if deal.above() and self.kind_of(party) == "unknown":
                for v in self.steady(purpose, place):
                    about(party).push(v, -deal.above(), 0)
                    about(party).sell(v, deal.above() if self.pays(v) else 0, 0)
                about(party).touch(line_at("disposal-gains") if CHART[at].line == "plant" else at, deal.above())
                about(party).saw(*(e for e, *_ in deal.trail))
        for (_, _, party, _, _, purpose), deal in self.ever_sold().items():
            if deal.above() and self.kind_of(party) == "unknown":
                for v in self.orders(purpose):
                    about(party).push(v, -deal.above(), 0)
                    about(party).sell(v, deal.above(), 0)
                    about(party).saw(*(e for e, *_ in deal.trail))
        for party, row in self.trusted().items():
            if self.kind_of(party) == "unknown":
                d, unpaid = about(party), sum(x.amount for x in row.losses if not x.whole and not x.friendly)
                low, high = d.shifts.get("without-friends", (0, 0))
                if min(low, -unpaid) or high:
                    d.shifts["without-friends"] = min(low, -unpaid), high
                self.may_never_come(d, row)
                self.may_go_back(d, row)
        for row in self.dears():
            if row["open"] and self.kind_of(row["party"]) == "unknown":
                self.dearly(about(row["party"]), row)
        for d in groups.values():
            d.earlier = all(e.effective <= self.now.start for e in d.entries) and not {"solvent", "pays-debts"} & set(d.shifts)
        return [groups[party] for party in sorted(groups)]

    def friend_doubts(self):
        out = []
        came = lambda row: row.paid + row.above
        for kind, friend, amount, fill in (("friend-owes", True, lambda row: row.rest(), self.may_never_come), ("friend-paid", True, came, self.may_go_back), ("paid-in-lately", False, came, self.may_go_back)):
            for party, row in self.trusted().items():
                if self.kind_of(party) != "unknown" and (self.kind_of(party) == "related") == friend:
                    d = Doubt(kind, "cr", amount(row), party=party)
                    fill(d, row)
                    out.append(d)
        return out

    def late_doubts(self):
        rows, entries = self.lateness()
        d = Doubt("late-receipts", "cr", max([0] + [abs(amount) for v, (_, _, amount) in rows.items() if self.board[v].unit == "cr"]))
        for v, (_, _, amount) in rows.items():
            sold = self.sold_late(v)
            d.push(v, min(amount, 0), max(amount, 0))
            d.sell(v, max(-sold, 0), max(sold, 0))
        d.saw(*entries)
        return [d]

    def dear_doubts(self):
        out = {}
        for row in self.dears():
            if row["open"] and self.kind_of(row["party"]) == "related":
                d = out.setdefault(row["party"], Doubt("dear-from-friend", "cr", 0, party=row["party"]))
                d.amount += row["open"]
                self.dearly(d, row)
        return list(out.values())

    def dearly(self, d, row):
        d.touch(line_at(row["thing"][0]), row["open"])
        self.give(d, "solvent", row["open"], self.in_things(row["cells"], row["open"]))
        d.saw(*(e for e, _ in row["trail"]))

    def trip_doubts(self):
        groups = {}
        for t in self.trips():
            about = {"item": t["item"], "party": t["party"], "place": t["place"], "purpose": t["purpose"]}
            if t["early"] and not self.orders(t["purpose"]):
                continue
            d, sums, stored, cells = groups.setdefault((*about.values(), t["early"], t["plant"]), (Doubt("round-trip", f"item:{t['item']}", **about), collections.Counter(), collections.Counter(), []))
            d.amount, d.earlier = d.amount + t["units"], t["early"]
            d.saw(*t["ends"])
            cells += t.get("cells", [])
            for v, change in self.undoing(d, t):
                d.sell(v, (t["sold"] if t["here"] or v in self.orders(t["purpose"]) else 0) if self.pays(v) else 0, 0)
                sums[v] += change
                stored[v] -= change if t["done"] else 0
        for (*_, plant), (d, sums, stored, cells) in groups.items():
            cells += sorted((c for c in self.book.cells if of(c).line == ("plant" if plant else "stock") and c.item == d.about["item"]), key=sort_key)
            for v, change in sums.items():
                self.give(d, v, max(-change, 0), self.in_things(cells, min(-change, stored[v])))
                d.push(v, 0, max(change, 0))
        return [groups[key][0] for key in sorted(groups)]

    def undoing(self, d, t):
        yield from ((v, t["worth"]) for v in self.orders(t["purpose"]))
        if t["early"]:
            return
        again = lambda line, amount: amount if self.now.repeats(line_at(line)) else 0
        sold, cost = (t["sold"], t["cost"]) if t["here"] else (0, 0)
        won, lost = (("disposal-gains", max(sold - cost, 0)), ("impairment", max(cost - sold, 0))) if t["plant"] else (("sales", sold), ("cost-of-sales", cost))
        for line, amount in (won, lost, ("plant" if t["plant"] else "stock", t["worth"] if t["done"] else t["cost"])):
            d.touch(line_at(line), amount)
        yield "repeats", again(*lost) - again(*won) - again("other-costs", max(t["paid"] - t["sold"], 0) if t["done"] else 0)
        yield "solvent", t["worth"]
        for v in ["earned", *self.steady(t["purpose"], t["place"]), *([] if self.friendly(t["ends"][0]) else ["without-friends"])]:
            yield v, t["change"]

    def dearest(self, item, units):
        cost, asks = 0, self.worths().get(item, {"asks": []})["asks"]
        for q in asks:
            taken = min(self.depth(q), units)
            cost, units = cost + taken * int(q["price"]), units - taken
        return None if units > 0 else cost

    def unpriced_doubts(self):
        groups = {}
        for e, cell, units, bag in self.inputs():
            item, purpose, place = good(cell.unit)[0], cell.purpose or e.at["purpose"], cell.place or e.at["place"]
            early = e.effective <= self.now.start
            if early and not self.orders(purpose):
                continue
            d, ways = groups.setdefault((item, purpose, place, early), (Doubt("unpriced-cost", f"item:{item}", item=item, purpose=purpose, place=place), collections.Counter()))
            d.amount, d.earlier = d.amount + units, early
            d.inputs.update(bag)
            ways[of(cell).at] += units
            d.saw(e)
        out = []
        for _, (d, ways) in sorted(groups.items(), key=lambda g: g[0]):
            if d.amount <= 0:
                continue
            d.inputs = {name: units for name, units in d.inputs.items() if units > 0}
            costs, gone = [self.dearest(name, units) for name, units in d.inputs.items()], 0
            cost = None if None in costs else sum(costs)
            for at, units in sorted(ways.items()):
                before = None if cost is None else share(cost, gone, d.amount)
                gone += units
                line = {"out:sold": "cost-of-sales", "out:lost": "casualties", "out:given": "aid-given"}.get(CHART[at].code)
                if line and not d.earlier:
                    d.touch(line_at(line), None if cost is None else share(cost, gone, d.amount) - before)
            for v in self.orders(d.about["purpose"]) if d.earlier else self.named(d.about["purpose"], d.about["place"]):
                d.push(v, None if cost is None else -cost, 0)
            out.append(d)
        return out

    def price_doubts(self):
        out, common = [], ("earned", "without-friends", "solvent", *(["repeats"] if self.now.repeats(line_at("impairment")) else []))
        def short(line, amount, item, place, lot, purpose=""):
            if amount:
                d = Doubt("impairment-indicated", "cr", amount, item=item, place=place, lot=lot, purpose=purpose)
                d.touch(line_at(line), amount)
                d.lose([*common, *self.paying(purpose, place)], self.thing(line, item, place, lot, ""), amount)
                for v in filter(self.pays, self.paying(purpose, place)):
                    d.stuck[v] += amount
                if not purpose:
                    self.blame(d, self.thing(line, item, place, lot, ""), amount)
                out.append(d)
        for item, w in self.worths().items():
            for p in w["pools"]:
                short(p["line"], p["loss"], item, p["place"], p["lot"])
        for j in self.works():
            short("work-in-progress", j["loss"], j["products"][0]["item"] if len(j["products"]) == 1 else "", j["place"], j["lot"], j["purpose"])
        return out

    def untested_doubts(self):
        out = {}
        for item, w in self.worths().items():
            rows = [(p["line"], p["place"], p["lot"], p["blind"], {self.thing(p["line"], item, p["place"], p["lot"], ""): p["blind"]}) for p in w["pools"]]
            for s in w["supply"]:
                place, amount = s["place"] or "", int(s["untestedCost"])
                cells = [c for c in sorted(self.book.cells, key=sort_key) if of(c).line == "stock" and self.scope(c.item, c.place) == (item, place)]
                rows.append(("stock", place, "", amount, self.in_things(cells, amount)))
            for line, place, lot, amount, takes in (row for row in rows if row[3] > 0):
                d = out.setdefault((item, line, place, lot), Doubt("price-not-tested", "cr", 0, item=item, place=place, lot=lot))
                d.amount += amount
                d.touch(line_at(line), amount)
                self.give(d, "solvent", amount, takes)
        for j in (j for j in self.works() if j["blind"]):
            d = out["job", j["lot"]] = Doubt("price-not-tested", "cr", j["blind"], item=j["products"][0]["item"] if len(j["products"]) == 1 else "", place=j["place"], lot=j["lot"], purpose=j["purpose"])
            d.touch(line_at("work-in-progress"), j["blind"])
            d.lose(["solvent"], self.thing("work-in-progress", d.about["item"], j["place"], j["lot"], ""), j["blind"])
        return list(out.values())

    def still_doubts(self):
        now, groups = self.now, {}
        allowed, work = collections.Counter(), {}
        for c in self.book.cells:
            if of(c).code == "asset:allowance":
                allowed[(c.lot, c.party)] -= now.last[c]
            if is_contract(c) and c.purpose:
                work[c.lot] = min(work.get(c.lot, c.purpose), c.purpose)
        for o in self.opens():
            goods = o.cell.unit != "cr"
            c, left = o.cell, o.gone if goods else o.late
            if o.kind not in ("owed-to-us", "tied-up"):
                continue
            if o.kind == "owed-to-us":
                used = min(max(allowed[(c.lot, c.party)], 0), left)
                allowed[(c.lot, c.party)] -= used
                left -= used
            if not left:
                continue
            purpose = (work.get(c.lot) or (self.origin(now).owners.get(c.lot, "") if o.kind == "owed-to-us" else "")) if c.lot else ""
            line = line_at("stock") if goods else head(c)
            key = (line, c.party, c.place, purpose)
            d = groups.setdefault(key, Doubt("sits-still", party=c.party, place=c.place, purpose=purpose, lot=c.lot))
            if d.about["lot"] != c.lot:
                d.about["lot"] = ""
            d.amount += left
            d.touch(line, left)
            for e in o.rests:
                d.saw(e)
            thing = self.thing("stock", good(c.unit)[0], c.place, "", "") if goods else self.thing_of(c)
            d.lose([*self.named(purpose, c.place), "solvent"], thing, left)
            for v in filter(self.pays, self.named(purpose, c.place)):
                d.stuck[v] += left
            if not purpose:
                self.blame(d, thing, left)
        return [groups[k] for k in sorted(groups)]

    def claim_doubts(self):
        order = {(p["id"], g["metric"]): i for i, (p, g) in enumerate((p, g) for p in self.listed("purpose") for g in p["goals"])}
        out = []
        for name, metric in sorted((k for k in self.goals() if k in order), key=order.get):
            told = self.goals()[(name, metric)]["told"]
            if told:
                d = Doubt("claimed-result", f"metric:{metric}", told, purpose=name)
                d.push(f"reached:{name}:{metric}", min(told, 0), max(told, 0))
                out.append(d)
        return out

    def verdicts(self):
        return [v.show() for v in self.board.values()]

    def owner(self, purpose):
        for name in self.up("purpose", purpose):
            rows = next((p["revisions"] for p in self.listed("purpose") if p["id"] == name), [])
            now = [r for r in rows if int(r["effectiveMs"]) <= self.now.end and int(r["admittedMs"]) <= self.now.known]
            if now:
                return now[-1]["officer"]
        return None

    def doubts(self):
        out, shared, names = [], self.shared(), {thing: f"t{i + 1}" for i, thing in enumerate(self.listed_things())}
        for i, d in enumerate(self.found):
            places = list(self.board)
            taken = lambda v: [{"thing": names[thing], "amount": str(amount)} for thing, amount in sorted(d.takes.get(v, {}).items(), key=lambda x: int(names.get(x[0], "t0")[1:])) if (v, thing) in shared]
            why = "turns" if d.turns else "jointly" if d.joint else "amount" if d.large else "sum" if d.over else None
            out.append({"id": f"d{i + 1}", "kind": d.kind, "unit": d.unit, "amount": str(d.amount), "worth": big(self.worth(d)), **{k: word(v) for k, v in d.about.items()},
                        "sinceMs": big(d.entries[0].time) if d.entries else None, "earlier": d.earlier, "material": why is not None, "why": why, "turns": d.turns, "over": d.over,
                        "inputs": [{"item": name, "units": str(units)} for name, units in sorted(d.inputs.items())],
                        "shifts": [{"verdict": v, "low": big(d.shifts[v][0]), "high": big(d.shifts[v][1]), "fewer": str(d.part(v).fewer), "more": str(d.part(v).more), "stuck": str(d.part(v).stuck),
                                    "wakes": d.part(v).wakes, "takes": taken(v)} for v in sorted(d.shifts, key=places.index)],
                        "lines": [{"line": CHART[at].line, "amount": big(amount)} for at, amount in sorted(d.lines.items())], "needs": NEEDS[d.kind],
                        "owner": self.owner(d.about["purpose"]), "count": str(len(d.entries)), "merged": "0", "entries": [e.id for e in d.entries]})
        return out

    def note(self, kind, side=None, line=None, subject=None, unit="cr", amount=None, of=None, count=None, oldest=None, needs=None, entries=(), sizes=None, **more):
        ids = [e.id for e in sorted({e.id: e for e in entries}.values(), key=lambda e: e.key())]
        return {"about": about(kind, side), "kind": kind, "side": side, "line": line, "subject": subject, "unit": None if amount is None else unit, "amount": big(amount), "of": big(of), "count": big(count),
                "oldestMs": big(oldest), "needs": needs, "entries": Listed(ids, sizes) if sizes else ids, **more}

    def notes(self):
        return [*self.unidentified_notes(), *self.goods_notes(), *self.count_notes(), *self.price_notes(), *self.soft_notes(), *self.promise_notes(), *self.weight_notes(),
                *self.related_notes(), *self.both_notes(), *self.trip_notes(), *self.lent_notes(), *self.pledge_notes(), *self.known_notes(), *self.handed_notes(), *self.deposit_notes(), *self.due_notes(),
                *self.wear_notes(), *self.help_notes(), self.tax_note(), *self.correction_notes(), *self.unsaid_notes(), *self.clock_notes(), *self.outside_notes(),
                *self.limit_notes(), *self.gap_notes()]

    def unidentified_notes(self):
        out = []
        for side, inward in (("in", True), ("out", False)):
            sums = collections.Counter()
            for e in self.now.all:
                when = "opening" if e.effective <= self.now.start else "arisen"
                for m in e.moves:
                    root = self.book.root(m)[1] if m.clears else m
                    if is_open(root.a) != is_open(root.b) and is_open(root.a) == inward:
                        if when == "opening":
                            sums["opening"] += -m.amount if m.clears else m.amount
                        else:
                            sums["identified" if m.clears else "arisen"] += m.amount
            if any(sums.values()):
                mine = [r.entry for r in self.roots() if r.inward == inward]
                out.append(self.note("unidentified", side, "unidentified", amount=sums["opening"] + sums["arisen"] - sums["identified"], count=len(mine) or None,
                                     oldest=mine[0].effective if mine else None, needs="the receipt, or who was on the other side and why", entries=mine,
                                     **{k: str(sums[k]) for k in ("opening", "arisen", "identified")}))
        return out

    def goods_notes(self):
        now, out = self.now, []
        strange = [c for c in self.book.cells if of(c).code in ("in:found", "out:missing") and real(c)]
        for unit, side in sorted({(c.unit, "in" if of(c).code == "in:found" else "out") for c in strange}):
            mine = [c for c in strange if c.unit == unit and (of(c).code == "in:found") == (side == "in")]
            opening, up, down = (sum(t[c] for c in mine) for t in (now.first, now.debit, now.credit))
            sums = (-opening, down, up) if side == "in" else (opening, up, down)
            if any(sums):
                opens = [o for o in self.opens() if o.cell in mine]
                out.append(self.note("unexplained-goods", side, None, good(unit)[0], unit, sums[0] + sums[1] - sums[2], None, len(opens),
                                     min((o.since for o in opens if o.since is not None), default=None), "what happened to the goods",
                                     [e for o in opens for e in o.pieces], opening=str(sums[0]), arisen=str(sums[1]), explained=str(sums[2])))
        lost = collections.Counter()
        for e in now.during:
            for cell, units in self.unsupported(e):
                lost[good(cell.unit)[0]] += units
        for name, group in itertools.groupby(self.piles().items(), key=lambda p: p[0][0]):
            rows = [self.figures(now, name, cells) for _, cells in group]
            held, whole = (sum(r[k] for r in rows) for k in ("unpriced", "closing"))
            if held:
                out.append(self.note("unpriced", "held", None, name, f"item:{name}", held, whole, needs="what the goods cost"))
            if lost[name]:
                out.append(self.note("unpriced", "used", None, name, f"item:{name}", lost[name], needs="what the goods cost"))
        return out

    def count_notes(self):
        out = []
        for state, needs in (("missing", "a first count"), ("late", "a count that was known by the cutoff"), ("stale", "a count younger than the age limit"),
                             ("open", "an entry for the difference"), ("differs", "the cause of the difference")):
            keys = [key for key in self.reported() if self.state(key) == state]
            worth = lambda key: abs(self.count_of(key)[3]) if key[0] == "cr" else self.worth_of(key, self.count_of(key)[3])
            told = [self.count_of(key)[0].entry if self.count_of(key)[0] else self.count_of(key)[1] for key in keys]
            told = [e for e in told if e]
            if keys:
                out.append(self.note("count", state, amount=sum(map(worth, keys)), count=len(keys), oldest=min((e.effective for e in told), default=None), needs=needs, entries=told))
        return out

    def price_notes(self):
        out = []
        for side in ("bid", "ask"):
            old = [(item, q) for item, w in self.worths().items() for q in w[side + "s"] if abs(self.now.end - int(q["atMs"])) > self.fresh]
            if old:
                out.append(self.note("stale-price", side, count=len(old), oldest=min(int(q["atMs"]) for _, q in old), needs="a quote younger than the age limit",
                                     names=[f"{item}:{q['place']}" for item, q in old]))
        return out

    def soft_notes(self):
        now, out = self.now, []
        for elements, flows in ((("asset", "liability", "equity"), False), (("revenue", "expense"), True), (("time", "operator"), True)):
            for (at, unit), cells in self.line_groups(elements):
                inside, sign = set(cells), natural(CHART[at].element, 1)
                posts = now.posts(now.during if flows else now.all, lambda c: c in inside)
                shifts = [] if flows else self.shifts(inside, sign)
                total = sum(sign * p.delta for p in posts)
                for kind, parts in weak_parts(posts, sign, shifts).items():
                    out += self.weak_note(kind, at, unit, parts, total, SOFT[kind])
        return out

    def weak_note(self, kind, at, unit, parts, total, needs):
        sums = netted(parts)
        seen = [e for e in self.now.all if e.id in sums]
        if seen:
            yield self.note(kind, CHART[at].element, CHART[at].line, None, unit, sum(sums.values()), total, len(seen), needs=needs, entries=seen, sizes=sums)

    def promise_notes(self):
        told = {"promised-to-pay": ("commitments", "to-pay", "delivery by the other side, payment or cancellation"),
                "promised-to-deliver": ("commitments", "to-deliver", "delivery or cancellation"), "claimed": ("insurance-claims", "asked-for", "payment or refusal"),
                "exposed": ("exposure", "at-most", "the end of the promise")}
        oldest = lambda group: min((o.since for o in group if o.since is not None), default=None)
        pieces = lambda group: [e for o in group for e in o.pieces]
        signed = lambda group: sum(-o.amount if o.wrong else o.amount for o in group)
        out = []
        asked = sorted((o for o in self.opens() if o.kind in told), key=lambda o: (of(o.cell).at, o.cell.account, o.cell.unit))
        for (_, account, unit), group in itertools.groupby(asked, key=lambda o: (of(o.cell).at, o.cell.account, o.cell.unit)):
            group = list(group)
            kind, side, needs = told[group[0].kind]
            out.append(self.note(kind, side, None, account, unit, signed(group), None, len(group), oldest(group), needs, pieces(group)))
        for unit in sorted({o.cell.unit for o in self.opens() if o.wrong}):
            group = [o for o in self.in_order() if o.wrong and o.cell.unit == unit]
            out.append(self.note("wrong-side", unit=unit, amount=sum(o.amount for o in group), count=len(group), oldest=oldest(group),
                                 needs="a claim or a debt on its own side", entries=pieces(group)))
        out += self.unstated_notes()
        still = collections.defaultdict(list)
        for o in self.opens():
            for at, unit, amount in ((of(o.cell).at, o.cell.unit, o.late), (line_at("stock"), "cr", o.gone)):
                if amount:
                    still[o.kind, at, unit].append((amount, o.rests))
        for (kind, at, unit), group in sorted(still.items()):
            rests = [e for _, found in group for e in found]
            out.append(self.note("sits-still", kind, CHART[at].line, None, unit, sum(amount for amount, _ in group), None, len(group), min(e.effective for e in rests),
                                 "outside evidence that it will come back, or a write-down", rests))
        return out

    def unstated_notes(self):
        key = lambda o: (o.cell.lot, "" if o.cell.lot else o.cell.party)
        mark = lambda o, *words: o.kind == "work" and not o.wrong and (o.cell.account.split(":") + [""])[2] in words
        told = {key(o) for o in self.opens() if o.kind in ("promised-to-pay", "promised-to-deliver", "exposed")}
        open_ended = [o for o in self.opens() if (o.kind == "held-for-others" and not o.wrong or mark(o, "contract", "custody")) and key(o) not in told]
        pieces = lambda group: [e for o in group for e in o.pieces]
        oldest = lambda group: min((o.since for o in group if o.since is not None), default=None)
        out = []
        if open_ended:
            names = sorted({o.cell.lot or o.cell.party or "unnamed" for o in open_ended})
            out.append(self.note("exposure", "not-stated", count=len(names), oldest=oldest(open_ended), needs="the most it could cost if all goes wrong", entries=pieces(open_ended), names=names))
        unsure = [o for o in self.opens() if mark(o, "uncertain")]
        if unsure:
            out.append(self.note("uncertain", count=len(unsure), oldest=oldest(unsure), needs="a later record or a count that settles it", entries=pieces(unsure)))
        return out

    def in_order(self):
        rooted = lambda o: is_open(o.cell)
        return sorted((o for o in self.opens() if not rooted(o)), key=lambda o: sort_key(o.cell)) + [o for o in self.opens() if rooted(o)]

    def weight_notes(self):
        out = []
        for side, axis, key in (("revenue-by-party", "party", "revenue"), ("owed-to-us-by-party", "party", "owedToUs"), ("owed-by-us-by-party", "party", "owedByUs"),
                                ("revenue-by-place", "place", "directRevenue"), ("held-by-place", "place", "directHolds")):
            parts = list(self.parts(axis))
            total = sum(max(p[key], 0) for p in parts)
            out += [self.note("concentration", side, None, p["id"], amount=p[key], of=total) for p in parts if p["id"] and p[key] > 0 and p[key] * 10 >= total]
        return out

    def related_notes(self):
        now, out, rest = self.now, [], []
        for part in self.parts("party"):
            name, own = part["id"], part["own"]
            kind = part["known"]["kind"] if part["known"] else "unknown"
            goods = self.dealt_goods(own if name else [])
            sums = {k: part[k] for k in ("revenue", "cost", "above", "owedToUs", "owedByUs", "tied")} if name else {k: part[k] for k in ("revenue", "above")}
            sums.update(zip(("gained", "lost"), self.prices(name)))
            sums["count"] = 0
            if name:
                nets = collections.Counter()
                for p in now.posts(now.during, lambda c: earning(c) and c in own):
                    nets[p.entry.id] += p.delta
                sums["count"] = sum(1 for v in nets.values() if v)
            if not any(v for k, v in sums.items() if k != "count") and not any(v for units in goods.values() for v in units.values()):
                sums["dead"] = 1
            if kind == "unknown":
                rest.append((name, sums, goods))
            elif kind in ("self", "member", "related", "authority") and "dead" not in sums:
                out.append(self.tie(kind, name, sums, goods))
        live = [r for r in rest if "dead" not in r[1]]
        if live:
            sums, goods = collections.Counter(), collections.defaultdict(collections.Counter)
            for _, own, traded in rest:
                sums.update({k: v for k, v in own.items() if k != "dead"})
                for item, units in traded.items():
                    goods[item].update(units)
            if any(v for k, v in sums.items() if k != "count") or any(v for units in goods.values() for v in units.values()):
                row = self.tie("unknown", None, sums, goods)
                row.update(needs="a kind for each of them, in the policy", parties=str(sum(1 for name, _, _ in live if name)))
                out.append(row)
        return out

    def dealt_goods(self, cells):
        goods = collections.defaultdict(collections.Counter)
        for c in cells:
            if of(c).code in TRADES and real(c):
                goods[good(c.unit)[0]][TRADES[of(c).code]] += natural(of(c).element, self.now.turn(c))
            if of(c).code == "held:away" and real(c):
                goods[good(c.unit)[0]]["holds"] += self.now.last[c]
        return goods

    def goods_rows(self, goods):
        price = lambda item, way: next((q["price"] for q in self.worths().get(item, {way: []})[way] if self.depth(q) > 0), None)
        return [{"item": item, **{k: str(goods[item][k]) for k in (*TRADES.values(), "holds")}, "bid": price(item, "bids"), "ask": price(item, "asks")}
                for item in sorted(goods) if any(goods[item].values())]

    def tie(self, side, name, sums, goods):
        rows = self.goods_rows(goods)
        return self.note("related-party", side, None, name, amount=sums["revenue"] - sums.get("cost", 0), count=sums["count"],
                         **{k: str(sums.get(k, 0)) for k in ("revenue", "cost", "above", "gained", "lost", "owedToUs", "owedByUs", "tied")}, goods=rows)

    def trip_notes(self):
        groups, out = collections.defaultdict(list), []
        for t in (t for t in self.trips() if not t["early"]):
            groups[((0 if t["done"] else 2) if t["here"] else 1, t["item"], t["plant"], t["party"])].append(t)
        for t in (t for t in self.taken_out() if not t["early"]):
            groups[3, t["item"], t["plant"], t["party"]].append(t)
        for (when, item, plant, party), trips in sorted(groups.items()):
            total = lambda key: sum(t[key] for t in trips)
            seen = {e.id: e for t in trips for e in t["ends"]}
            out.append(self.note("round-trip", ("sold-and-bought-back", "sold-before", "undone-after-the-end", "already-taken-out")[when], "plant" if plant else "stock", party, f"item:{item}", total("units"), None, len(seen),
                                 min(t["ends"][0].effective for t in trips), "nothing, the books show no sale" if when == 3 else "the two trades as one, without a sale", seen.values(),
                                 **{key: str(total(key)) for key in ("sold", "cost", "paid", "change")}))
        return out

    def known_notes(self):
        turned = lambda element, wanted: sum(natural(element, self.now.turn(c)) for c in self.book.cells if of(c).element == element and wanted(c))
        aimed = turned("expense", lambda c: c.purpose) + self.carried_over(self.now, None)[1]
        parts = (("cost-with-a-purpose", aimed, turned("expense", lambda c: True)), ("revenue-with-a-known-party", turned("revenue", lambda c: self.dealing(c) != "unknown"), turned("revenue", lambda c: True)))
        return [self.note("attribution", side, amount=amount, of=total) for side, amount, total in parts if total]

    def tax_note(self):
        now, cells = self.now, self.book.cells
        charged = sum(now.turn(c) for c in cells if of(c).line == "tax")
        book = -sum(now.turn(c) for c in cells if earning(c)) + charged
        paid = -sum(f[3] for f in self.flows(now) if of(f[2]).line == "tax")
        due = lambda table: str(-sum(table[c] for c in cells if of(c).line == "tax-due"))
        return self.note("tax", None, "tax", amount=charged, of=book, needs="the taxable result by authority", bookResult=str(book), taxable=None, paidDirect=str(paid),
                         dueOpening=due(now.first), dueClosing=due(now.last))

    def correction_notes(self):
        if not self.then:
            return []
        sums = collections.defaultdict(list)
        for e in self.again.all:
            if e.id in self.then.ids:
                continue
            for m in e.moves:
                for c, d in ends(m):
                    if earning(c):
                        sums[(len(CHART), "equity", "result")].append((e, -d))
                    if of(c).element in MONEY and (not earning(c) or e in self.again.during):
                        sums[(head(c), of(c).element, of(c).line)].append((e, natural(of(c).element, d)))
        out = []
        for (_, side, line), parts in sorted(sums.items()):
            nets = collections.Counter()
            for e, amount in parts:
                nets[e.id] += amount
            seen = [e for e in self.again.all if nets[e.id]]
            if seen:
                out.append(self.note("correction", side, line, amount=sum(nets.values()), count=len(seen), needs="a word on why it was late", entries=seen, sizes=nets,
                                     method=str(sum(amount for e, amount in parts if e.kind == "method"))))
        return out + self.reissue_notes()

    def reissue_notes(self):
        if self.same:
            return []
        def basics(look):
            sums = self.net(look)
            total = lambda wanted: sum(look.last[c] for c in self.book.cells if wanted(of(c)))
            debts = total(lambda k: k.element == "liability")
            net = sums["repeatable"] + sums["once"]
            return net, sums["repeatable"], net - self.aided(look) - self.stays(look) - self.favor(look)[0], total(lambda k: k.element == "asset") + debts, total(lambda k: k.line == "cash") + debts
        sign = lambda v: (v > 0) - (v < 0)
        answers = lambda look: [sign(v) if i < 3 else v >= 0 for i, v in enumerate(basics(look))]
        names = [n for n, a, b in zip(BASICS, answers(self.then), answers(self.again)) if a != b]
        changes = collections.Counter()
        for c in self.book.cells:
            if of(c).element in MONEY:
                changes[head(c)] += self.again.turn(c) - self.then.turn(c) if earning(c) else self.again.last[c] - self.then.last[c]
        largest = max(map(abs, changes.values()), default=0)
        if not names and largest <= self.limit:
            return []
        return [self.note("prior-needs-restating", "verdict" if names else "amount", amount=largest, of=self.limit, count=len(names),
                          needs="the earlier report issued again, marked restated", names=names)]

    def batch(self, kind, entries, needs, side=None):
        if entries:
            yield self.note(kind, side, amount=sum(e.credits() for e in entries), count=len(entries), oldest=min((e.time for e in entries if e.time is not None), default=None),
                            needs=needs, entries=entries, sizes=self.weights(entries))

    def weights(self, entries):
        return {e.id: e.credits() + 1 for e in entries}

    def clock_notes(self):
        shown = [e for e in self.book.entries if e not in self.now.hidden]
        for side, needs in (("effective", "the time it happened, it is left out until then"), ("admitted", "the time it entered the books, it is left out until then"),
                            ("observed", "the time it was seen")):
            yield from self.batch("clock-missing", [e for e in shown if getattr(e, side) is None], needs, side)

    def outside_notes(self):
        now = self.now
        yield from self.batch("suspected-repeat", self.twins(), "proof that these are two events and not one")
        yield from self.batch("admitted-late", [e for e in now.during if e.admitted > now.end], "nothing, they are counted")
        unseen = [e for e in now.hidden if e.admitted is not None and e.admitted > now.known]
        sides = {e.id: self.aftermath(e) for e in now.hidden if e not in unseen}
        for side in AFTER:
            yield from self.batch("after-the-period", [e for e in now.hidden if sides.get(e.id) == side], "a look, the next report counts them", side)
        yield from self.batch("known-later", unseen, "a later report, these arrived after the cutoff")
        if self.book.repeats:
            yield self.note("repeated-lines", count=self.book.repeats, needs="nothing, each was read once")

    def aftermath(self, e):
        code, line = (lambda c: of(c).code), (lambda c: of(c).line)
        dealt = lambda c, way: bool(c.party) and any(code(x) == way and (x.unit, x.party) == (c.unit, c.party) and self.now.turn(x) for x in self.book.cells)
        tests = {
            "asset-lost": lambda a, b: line(a) == "plant" and code(b) == "expense:loss" or (code(a), code(b)) == ("held:service", "out:lost"),
            "loan-repaid": lambda a, b: line(a) == "loans" and is_cash(b) or is_cash(a) and line(b) == "borrowings",
            "came-back": lambda a, b: of(b).element == "held" and (code(a) in ("out:sold", "out:given") or code(a) == "held:away" != code(b) or code(a) == "in:bought" and dealt(a, "out:sold")),
            "went-back": lambda a, b: of(a).element == "held" and (code(b) in ("in:bought", "in:given") or code(b) == "out:sold" and dealt(b, "in:bought")) or (code(a), code(b)) == ("held:custody", "custody:owner")}
        return next((side for side, test in tests.items() if any(test(m.a, m.b) for m in e.moves)), "counted-otherwise" if e.id in self.strays() else "other")

    def limit_notes(self):
        worth = sum(v for c, v in self.now.first.items() if of(c).element in ("asset", "liability"))
        if self.limit and self.limit * 100 > worth:
            yield self.note("high-limit", "materiality", amount=self.limit, of=worth, needs="a reason, one part in a hundred of opening net assets is usual", reason=self.reason)
        if not self.then or self.same:
            return
        start, end = self.now.start, self.then.end
        if start != end:
            yield self.note("policy-change", "period-gap", unit="ms", amount=start - end, needs="a report about the time between the two periods", then=str(end), now=str(start))
        spans = [look.end - look.start for look in (self.then, self.now)]
        if spans[0] != spans[1]:
            yield self.note("policy-change", "period-length", unit="ms", amount=spans[1], of=spans[0], needs="the reason, the date and the effect of the change", then=str(spans[0]), now=str(spans[1]))

    def gap_notes(self):
        gap = lambda side, names, needs, amount=None: [self.note("policy-gap", side, amount=amount, count=len(names), needs=needs, names=names)] if names else []
        out = []
        for axis in ("purpose", "place", "party"):
            known = {x["id"] for x in self.listed(axis)}
            out += gap(f"{axis}-not-listed", [name for name in self.tree(axis) if name not in known], "a row in the policy")
        out += gap("member-without-place", [p["id"] for p in self.listed("party") if p["kind"] == "member" and not self.has_place(p["id"])], "the lockers and ships of the pilot, as places below their name")
        purposes, goals = self.listed("purpose"), self.goals().items()
        out += gap("purpose-without-goal", [p["id"] for p in purposes if not any(int(g["amount"]) for g in p["goals"]) and p["aim"] != "earn"], "a goal above zero, in native units")
        out += gap("purpose-without-date", [p["id"] for p in purposes if not p["revisions"]], "the time its aim and goals were set")
        for side, state, needs in (("goal-without-result", "unknown", "a recorded result"), ("goal-set-late", "set-late", "a goal set before the work")):
            out += gap(side, [f"{name}:{metric}" for (name, metric), g in goals if g["row"]["state"] == state], needs)
        loose = [f"{item}:{place}" for (item, place), cells in self.piles().items() if self.stocked(cells) > 0 and self.usage(item, place) is None]
        out += gap("stock-without-use", loose, "a designation, until then it is for sale")
        blind = [j for j in self.works() if j["blind"] != 0]
        out += gap("price-not-tested", [item for item, w in self.worths().items() if w["untested"] > 0] + ["lot:" + j["lot"] for j in blind],
                   "an independent bid for what is for sale, three periods of use or a floor for what is for use, what an open job will give",
                   sum(w["blind"] for w in self.worths().values()) + sum(j["cost"] if j["blind"] is None else j["blind"] for j in blind))
        out += gap("bid-at-most", [item for item, w in self.worths().items() if w["most"]] + ["lot:" + j["lot"] for j in self.works() if j["most"]],
                   "the fee and tax at the place of the bid, and what the way there costs")
        out += gap("bid-without-depth", [item for item, w in self.worths().items() if any(q.get("depth") is None for q in w["bids"])], "the units each bid takes")
        out += gap("bid-below-half", sorted({f"{q['item']}:{q['place']}" for q in self.hopes if int(q["atMs"]) <= self.now.known}), "a bid of at least half of what others ask")
        for side, absent, needs in (("no-materiality", self.limit == 0, "an amount, until then every open amount is material"),
                                    ("no-baseline", self.p.get("baseline") is None, "the service to maintain"),
                                    ("no-public-subjects", self.p.get("public") is None, "who the public counters belong to"),
                                    ("no-prior", self.p.get("prior") is None, "the period and cutoff of the report before")):
            out += gap(side, ["policy"] if absent else [], needs)
        empty = [name for name in SECTIONS if not getattr(self, name)()] + ([] if self.board else ["verdicts"]) + ([] if self.late() else ["late"]) + ([] if self.found else ["doubts"]) + ([] if self.things() else ["things"])
        if empty:
            out.append(self.note("not-applicable", count=len(empty), names=empty))
        return out + [self.note("not-reported", None, "replacement", count=1, needs="the replacement and growth schedule")]

    def failing(self):
        now, out = self.now, set()
        money = lambda c: of(c).line in ("cash", "restricted", "stock", "work-in-progress", "plant", "rights") and not of(c).contra
        if any(table[c] < 0 for table in (now.first, now.last) for c in self.book.cells if money(c)):
            out.add("nothing-below-zero")
        if any(int(v) < 0 for row in self.resources() for v in (row["opening"], *row["states"].values())) or any(int(row["counted"] or 0) < 0 for row in self.counts()):
            out.add("nothing-below-zero")
        if any(now.last[c] > 0 for c in self.book.cells if of(c).contra):
            out.add("contra-reduces-its-line")
        if any(row["outstanding"] != row["closing"] or int(row["opening"]) + int(row["issued"]) - int(row["retired"]) + int(row["other"]) != int(row["closing"])
               for row in self.instruments()):
            out.add("registers-agree")
        if any(int(row[k]) < 0 for row in self.hours() for k in (*ACTS, "notRecorded") if row[k] is not None):
            out.add("hours-fit-the-period")
        blanks = collections.defaultdict(collections.Counter)
        for row in self.resources():
            blanks[row["item"]].update(held=int(row["closing"]), blank=int(row["unpriced"]))
        if any(sums["blank"] < 0 or sums["blank"] > max(sums["held"], 0) for sums in blanks.values()):
            out.add("unpriced-within-stock")
        for row in self.parties():
            if row["kind"] == "self" and any(int(row[k]) for k in ("revenue", "cost", "owedToUs", "owedByUs")):
                out.add("own-dealings-eliminated")
            if row["kind"] == "member" and any(part["line"] != "labor" for part in row["lines"]):
                out.add("own-dealings-eliminated")
        return out

    def status(self):
        broken, material = self.failing(), [f"d{i + 1}" for i, d in enumerate(self.found) if d.turns or d.joint or d.large or d.over]
        changed = [row["line"] for part in (self.position(), self.performance()) for row in part if self.same and row["prior"]["then"] != row["prior"]["now"]]
        reasons = [{"reason": reason, "count": str(len(names)), "names": sorted(names) if reason == "a-check-fails" else names} for reason, names in (
            ("a-check-fails", broken), ("an-open-item-could-change-a-decision", material), ("restates-the-prior-report", changed)) if names]
        return None if broken else "provisional" if material else "restated" if changed else "closed", reasons
