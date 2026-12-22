"""The second close on entries that nobody can show, date or tell apart: what else may have happened, and what that adds to the worst of the other doubts about the same deal"""

import collections
import functools

from close_deals import THINGS, Deal, waiver
from close_reference import CHART, earning, ends, of, share, sort_key

FIRM = ("solvent", "pays-debts")
UNDOES = ("no-clock", "asserted", "no-evidence", "suspected-repeat")
World = collections.namedtuple("World", "kind posts sign sold kept")
Case = collections.namedtuple("Case", "kind entries lines wakes low high")
told = lambda m: m.basis == "asserted"


class Beside:
    def __init__(self):
        self.lost = self.stays = self.sold = self.owed = self.idle = 0
        self.takes, self.waits = collections.Counter(), collections.Counter()

    def worst(self, order):
        more = max(0, self.idle - self.owed)
        takes = collections.Counter(self.takes)
        takes.update(trimmed(dict(sorted(self.waits.items(), key=lambda x: order[x[0]])), more))
        return None if self.lost is None else self.lost + more, self.stays, self.sold, takes


def trimmed(takes, most):
    out, over = dict(takes), sum(takes.values()) - most
    for thing in reversed(list(out)):
        less = max(0, min(over, out[thing]))
        out[thing] -= less
        over -= less
    return {thing: amount for thing, amount in out.items() if amount}


class States:
    def doubted(self):
        twins = {e.id for e in self.twins()}
        for start, chain in self.chains.items():
            links = self.booked(start)
            if any(e in self.now.loose for e in chain) or start in twins or links and (not links[0].proven or any(told(m) for e in links for m in e.moves)):
                yield start

    @functools.lru_cache(None)
    def beside(self):
        weak, out, mends = set(self.doubted()), collections.defaultdict(Beside), collections.Counter()
        for deals, whole in ((self.trades(), False), (self.ever_sold(), True)):
            for key, deal in deals.items():
                _, _, party, _, place, purpose = key
                for start, _, above, stays in deal.bills:
                    if start not in weak:
                        continue
                    for v in self.orders(purpose) if whole else self.steady(purpose, place):
                        out[start, v].lost += above
                        out[start, v].sold += above if self.pays(v) and not waiver(key) else 0
                    if not whole and self.kind_of(party) == "related":
                        mends[start] += stays
        for (_, _, place, purpose, aside, early), row in self.favored(self.now).items():
            for start, amount in ((self.book.starts[e.id], amount) for e, amount in row[3]):
                if start in weak:
                    for v in self.orders(purpose) if early else self.paying(purpose, place):
                        out[start, v].lost += amount
                        out[start, v].stays += amount
                    mends[start] += 0 if early or aside else amount
        for d in self.bare_ones:
            for start, units in d.starts.items():
                for v, cost in d.costs.items() if start in weak else ():
                    side, part = out[start, v], None if cost is None else share(cost, units, d.amount)
                    side.lost = None if part is None or side.lost is None else side.lost + part
                    side.stays = None if part is None or side.stays is None else side.stays + part
        for party, row in self.trusted().items():
            self.beside_trust(party, row, weak, out)
        for start, v, amount, thing in self.sits_still():
            if start in weak:
                out[start, v].idle += amount
                out[start, v].waits[thing] += amount
        return out, mends

    def beside_trust(self, party, row, weak, out):
        def owes(start, v, amount, sold, takes):
            if start in weak:
                side = out[start, v]
                side.lost, side.sold, side.owed = None if side.lost is None else side.lost + amount, side.sold + sold, side.owed + amount
                side.takes.update(takes)
        kind = self.kind_of(party)
        if self.outside(party):
            for r in row.rests:
                for e, part in r.parts:
                    owes(self.book.starts[e.id], "solvent", part, 0, self.in_things(r.cells, part))
            for x in row.losses:
                sold = x.fair if self.sells(x.line) else 0
                for v in self.orders(x.purpose) if x.whole else self.steady(x.purpose, x.place):
                    owes(x.start, v, x.fair, sold if self.pays(v) else 0, self.drawn(x.owed, x.fair))
                if not x.whole:
                    for v in ["earned", *(["repeats"] if self.now.repeats(x.line) else []), *(["without-friends"] if kind == "unknown" and not x.friendly else [])]:
                        owes(x.start, v, x.amount, 0, self.drawn(x.owed, x.amount))
        for start, back, soon in row.backs:
            if start in weak:
                out[start, "solvent"].lost += back
                out[start, "pays-debts"].lost += soon

    def worlds(self, start):
        chain, links = self.chains[start], self.booked(start)
        loose = sorted((e for e in chain if e in self.now.loose), key=lambda e: e.revision)
        every, sure = [(e, m) for e in links for m in e.moves], self.proved(links)
        if loose:
            yield self.world("no-clock", loose, lambda e, m: True, 1, every + [(e, m) for e in loose for m in e.moves])
        said = any(told(m) for _, m in every)
        if links and (said or not links[0].proven):
            kind, first = "asserted" if said else "no-evidence", links[:sure]
            for k in range(sure, len(links) + 1):
                yield self.without(kind, links, lambda e, m, gone=links[k:]: e in gone and not self.certain(e, m))
                if k == sure and self.left_over(first):
                    yield self.without(kind, links, lambda e, m: (e not in first or told(m)) and not self.certain(e, m))
        if start in {e.id for e in self.twins()}:
            yield self.without("suspected-repeat", links, lambda e, m: True)

    def without(self, kind, links, gone):
        return self.world(kind, links, gone, -1, [(e, m) for e in links for m in e.moves if not gone(e, m)])

    def world(self, kind, entries, wanted, sign, kept):
        posts = [touch for e in entries for touch in self.touches(e, lambda m, e=e: wanted(e, m))]
        return World(kind, posts, sign, self.sold_by(entries, wanted), kept)

    def cases(self, start):
        links, worlds = self.booked(start), list(self.worlds(start))
        beside, mends = self.beside()
        sure = self.proved(links)
        entries = {"no-clock": [e for e in self.chains[start] if e in self.now.loose], "suspected-repeat": links,
                   **{kind: [e for k, e in enumerate(links) if k >= sure or any(map(told, e.moves))] for kind in ("asserted", "no-evidence")}}
        out = {w.kind: Case(w.kind, entries[w.kind], {}, self.verdicts_named(entries[w.kind]) if w.kind == "no-clock" else {}, {}, {}) for w in worlds}
        found = []
        for w in worlds:
            verdicts, lines = self.effects(w.posts, w.sign)
            for at, delta in lines.items():
                out[w.kind].lines[at] = max(out[w.kind].lines.get(at, 0), abs(delta))
            stays = any(of(m.b).element == "out" for _, m in w.kept)
            if not stays and mends[start]:
                verdicts["without-friends"] = verdicts.get("without-friends", 0) + mends[start]
            found.append((w, verdicts, {v: w.sign * price for v, price in w.sold.items()}, stays, self.stakes(start, links, w.kept)))
        order = self.order_of_things()
        for v in {v for _, verdicts, sold, _, stakes in found for v in (*verdicts, *sold, *stakes)} & set(self.board):
            lost, leaves, sold, takes = beside[start, v].worst(order) if (start, v) in beside else (0, 0, 0, {})
            lows, highs = [], []
            for w, verdicts, sales, stays, stakes in found:
                gain, price = verdicts.get(v, 0), sales.get(v, 0)
                highs.append((gain, price))
                risk, unsold, _ = stakes.get(v, (0, 0, {}))
                kept = leaves if stays else 0
                lows.append(None if lost is None or kept is None else (gain - risk - kept + lost, price - unsold + sold))
            best, worst = max(highs), min((low for low in lows if low is not None), default=(0, 0))
            if best > (0, 0):
                out[found[highs.index(best)][0].kind].high[v] = max(best[0], 0), max(best[1], 0)
            if worst < (0, 0):
                w, _, _, _, stakes = found[lows.index(worst)]
                more = collections.Counter()
                if not self.pays(v):
                    for c, delta, _, _, owner in w.posts:
                        if of(c).element == "asset" and owner is None and (v != "pays-debts" or of(c).line == "cash"):
                            more[self.thing_of(c)] -= w.sign * delta
                    for part, sign in ((stakes.get(v, (0, 0, {}))[2], 1), (takes, -1)):
                        for thing, amount in part.items():
                            more[thing] += sign * amount if v != "pays-debts" or thing[0] == "cash" else 0
                out[w.kind].low[v] = worst[0], max(-worst[1], 0), trimmed(dict(sorted(more.items(), key=lambda x: order[x[0]])), -worst[0])
        return list(out.values())

    @functools.lru_cache(None)
    def order_of_things(self):
        first = {}
        for c in sorted((c for c in self.book.cells if of(c).element == "asset"), key=sort_key):
            first.setdefault(self.thing_of(c), len(first))
        return first

    def stakes(self, start, links, kept):
        if not kept:
            return {}
        first, out = kept[0][0], {}
        during = first in self.now.loose or first.effective > self.now.start
        def lose(v, amount, sold=0, takes=()):
            if amount or sold:
                had = out.setdefault(v, [0, 0, collections.Counter()])
                had[0] += amount
                had[1] += sold
                had[2].update(dict(takes))
        odds = self.odds(start, first.time or 0, kept)
        owed, back, soon = self.at_stake(links, kept, odds)
        price, open_ = sum(paid for _, paid, _ in odds), sum(amount for _, amount in owed)
        upto = told_ = 0
        for key, paid, above in odds:
            _, line, party, _, place, purpose = key
            upto += paid
            part = (share(min(open_, price), upto, price) if min(open_, price) else 0) - told_
            told_ += part
            for v in self.paying(purpose, place) if during else self.orders(purpose):
                lose(v, max(above, part), max(above, part) if self.pays(v) and not waiver(key) else 0)
            if part and during:
                for v in ["earned", *(["repeats"] if self.now.repeats(line) else []), *(["without-friends"] if self.kind_of(party) == "unknown" and not self.friendly(first) else [])]:
                    lose(v, part, 0, self.drawn(owed, part))
        lose("solvent", open_ + back, 0, self.drawn(owed, open_))
        lose("pays-debts", soon)
        return out

    def odds(self, start, time, kept):
        self.ever_sold()
        bids, out = self.ever_bids.given_back(start), []
        for key, (paid, units, _) in sorted(self.pieces(self.sides_of(kept))[0].items()):
            deal = Deal("sold")
            deal.book(paid, units, *(bids.take(key[3], time, units, key[4], False) if units > 0 else (0, 0, 0)))
            out.append((key, max(paid, 0), deal.above()))
        return out

    def at_stake(self, links, kept, odds):
        theirs = lambda c: self.kind(c) == "owed-to-us" and self.outside(c.party)
        then, now = collections.Counter(), collections.Counter()
        for sums, moves in ((then, [m for _, m in kept]), (now, [m for e in links for m in e.moves])):
            for m in moves:
                for c, d in ends(m):
                    sums[c] += d if theirs(c) else 0
        owed = [(c, max(0, min(then[c], self.now.last[c] + then[c] - now[c]))) for c in sorted({c for c in (*then, *now) if theirs(c)}, key=sort_key)]
        owed = [(c, amount) for c, amount in owed if amount]
        first = kept[0][0]
        if first.effective is not None and not self.lately(first):
            return owed, 0, 0
        open_, promised = sum(amount for _, amount in owed), sum(amount for c, amount in then.items() if theirs(c))
        back = max(0, min(sum(above for _, _, above in odds) - open_, sum(paid for _, paid, _ in odds) - max(0, promised)))
        whole = money = 0 if odds else -open_
        for e, _, c, d, other in self.sides_of(kept):
            capital = of(other).element != "equity" and (of(c).code == "equity:contributed" or of(c).code == "equity:distributed" and d > 0)
            if self.gift_of(e, c, other) or capital:
                whole -= d
                money -= 0 if of(other).line in THINGS else d
        return owed, back + max(0, whole), back + max(0, min(money, whole))

    def sides_of(self, kept):
        return [(e, None, c, d, other) for e, m in kept for (c, d), other in zip(ends(m), (m.b, m.a))]

    @functools.lru_cache(None)
    def weighed(self):
        return {start: self.cases(start) for start in self.doubted()}

    @functools.lru_cache(None)
    def facing(self):
        out = {}
        for start, deal in self.deals(self.now).items():
            mine = [e for e in deal if e in self.now.during]
            parties = self.dealt(mine, "unknown") if mine else ()
            if parties and not self.friendly(deal[0]) and sum(d for e in mine for m in e.moves for c, d in ends(m) if earning(c)):
                out[start] = min(parties)
        return out

    def weak_doubts(self, doubt):
        groups = {}
        for start, cases in self.weighed().items():
            for case in cases:
                if not (case.low or case.high or case.wakes or any(case.lines.values())):
                    continue
                purpose = max(case.entries, key=lambda e: e.revision).at["purpose"]
                d = groups.setdefault((UNDOES.index(case.kind), purpose), doubt(case.kind, purpose=purpose))
                for v, (down, fewer, takes) in case.low.items():
                    if v != "without-friends" or start not in self.facing():
                        d.push(v, down, 0)
                        d.sell(v, fewer, 0)
                        d.takes[v].update(takes)
                for v, (up, more) in case.high.items():
                    if v != "without-friends" or start not in self.facing():
                        d.push(v, 0, up)
                        d.sell(v, 0, more)
                for v, hours in case.wakes.items():
                    d.wake(v, hours)
                for at, amount in case.lines.items():
                    d.touch(at, amount)
                d.saw(*case.entries)
        return [groups[k] for k in sorted(groups)]

    def without_them(self, party):
        mine = [case for start, cases in self.weighed().items() if self.facing().get(start) == party for case in cases]
        return sum(case.low["without-friends"][0] for case in mine if "without-friends" in case.low), sum(case.high["without-friends"][0] for case in mine if "without-friends" in case.high)

    def sells(self, line):
        return CHART[line].code in ("revenue:goods", "revenue:service", "revenue:interest") or CHART[line].line == "disposal-gains"
