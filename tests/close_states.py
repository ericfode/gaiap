"""The second close on entries that nobody can show, date or tell apart: what else may have happened, and what that adds to the worst of the other doubts about the same deal"""

import collections
import functools

from close_deals import THINGS, Deal, divided, sent_in
from close_reference import CHART, earning, ends, head_of, of, share, sort_key
from close_rounds import Anew, Case, Face, Rest, Rounds, World

FIRM = ("solvent", "pays-debts")
UNDOES = ("no-clock", "asserted", "no-evidence", "suspected-repeat")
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
            links = self.own_links(start)
            if any(e in self.now.loose for e in chain) or start in twins or links and (not links[0].proven or any(told(m) for e in links for m in e.moves)):
                yield start

    @functools.lru_cache(None)
    def beside(self):
        weak, out, mends, stood, vowed = set(self.doubted()), collections.defaultdict(Beside), collections.Counter(), collections.Counter(), collections.Counter()
        weak |= {self.book.starts[name] for name, causes in self.causes.items() if name in self.now.ids and weak & set(causes)}
        for deals, whole in ((self.trades(), False), (self.ever_sold(), True)):
            for key, deal in deals.items():
                _, _, party, _, place, purpose = key
                for start, _, above, stays in deal.bills:
                    if start not in weak:
                        continue
                    for v in self.orders(purpose) if whole else self.steady(purpose, place):
                        out[start, v].lost += above
                        out[start, v].sold += above if self.pays(v) else 0
                    if not whole and (self.kind_of(party) == "related" or self.kind_of(party) == "unknown" and not self.friendly(self.book.by_id[start])):
                        stood[start] += stays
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
            for x in row.losses if self.kind_of(party) == "unknown" else ():
                vowed[x.start] += 0 if x.whole or x.friendly else x.amount
        for start, v, amount, thing in self.sits_still():
            if start in weak:
                out[start, v].idle += amount
                out[start, v].waits[thing] += amount
        return out, mends, {start: Rest(stood[start], vowed[start]) for start in {*stood, *vowed}}

    def beside_trust(self, party, row, weak, out):
        def owes(start, v, amount, sold, takes):
            if start in weak:
                side = out[start, v]
                side.lost, side.sold, side.owed = None if side.lost is None else side.lost + amount, side.sold + sold, side.owed + amount
                side.takes.update(takes)
        if self.outside(party) or row.risky:
            for r in row.rests:
                for e, part in r.parts:
                    owes(self.book.starts[e.id], "solvent", part, 0, self.in_things(r.cells, part))
            for x in row.losses:
                sold = x.fair if self.sells(x.line) else 0
                for v in self.orders(x.purpose) if x.whole else self.steady(x.purpose, x.place):
                    owes(x.start, v, x.fair, sold if self.pays(v) else 0, self.drawn(x.owed, x.fair))
                for v in self.claimed_by(x):
                    owes(x.start, v, x.amount, 0, self.drawn(x.owed, x.amount))
                if not x.whole:
                    for v in ["earned", *(["repeats"] if self.now.repeats(x.line) else []), *(["without-friends"] if row.risky and not x.friendly else [])]:
                        owes(x.start, v, x.amount, 0, self.drawn(x.owed, x.amount))
        for start, back, soon in row.backs:
            if start in weak:
                out[start, "solvent"].lost += back
                out[start, "pays-debts"].lost += soon

    def worlds(self, start):
        own, every, added = self.own_links(start), self.booked(start), sorted((e for e in self.chains[start] if e in self.now.loose), key=lambda e: e.revision)
        sure, said = self.proved(own), any(told(m) for e in own for m in e.moves)
        if added:
            yield self.world(start, "no-clock", every, lambda e, m: False, added)
        if own and (said or not own[0].proven):
            for k in range(sure, len(own) + 1):
                yield self.world(start, "asserted" if said else "no-evidence", every, lambda e, m, gone=own[k:]: e in gone and not self.certain(e, m))
                if k == sure and self.left_over(own[:sure]):
                    yield self.world(start, "asserted" if said else "no-evidence", every, lambda e, m: (e not in own[:sure] or told(m)) and not self.certain(e, m))
        if start in {e.id for e in self.twins()}:
            yield self.world(start, "suspected-repeat", every, lambda e, m: True)

    def face(self, kept):
        fresh = [m for e, m in kept if e in self.now.loose or e.effective > self.now.start]
        friendly = bool(self.dealt_in([m for _, m in kept], "related"))
        party = None if friendly else min(self.dealt_in(fresh, "unknown"), default=None)
        return Face(friendly, party, -sum(d for m in fresh for c, d in ends(m) if earning(c)))

    def apart(self, *sides):
        gain, guests = 0, collections.Counter()
        for sign, (face, rest) in zip((-1, 1), sides):
            gain += sign * (-rest.stays if face.friendly else face.result)
            if face.party is not None:
                guests["out", face.party] -= sign * (face.result + rest.stays)
                guests["owes", face.party] += sign * rest.owes
        return gain, {key: amount for key, amount in guests.items() if amount}

    @functools.lru_cache(None)
    def guests(self):
        out = collections.defaultdict(lambda: [0, 0])
        for deal in self.deals(self.now).values():
            face = self.face([(e, m) for e in deal for m in e.moves])
            if face.party is not None:
                out[face.party][0] -= face.result
        for (_, _, party, *_), deal in self.trades().items():
            if self.kind_of(party) == "unknown":
                out[party][0] -= sum(stays for start, _, _, stays in deal.bills if not self.friendly(self.book.by_id[start]))
        for party, row in self.trusted().items():
            if self.kind_of(party) == "unknown":
                out[party][1] += sum(x.amount for x in row.losses if not x.whole and not x.friendly)
        return out

    def freed(self, links, kept, left):
        verdicts = collections.Counter(self.effects([touch for e in links for touch in self.touches(e)], -1)[0])
        verdicts["without-friends"], guests = self.apart((self.face(kept), Rest()), (self.face(left), Rest()))
        sold, things = self.sold_by(links, lambda e, m: True), collections.Counter()
        for c, delta, _, _, owner in (touch for e in links for touch in self.touches(e)):
            if of(c).element == "asset" and owner is None:
                things[self.thing_of(c)] += delta
        gains = {v: (verdicts[v], -sold.get(v, 0)) for v in {*verdicts, *sold} & set(self.board) if (verdicts[v], sold.get(v, 0)) != (0, 0)}
        return World("", set(), (), False, gains, dict(gains), functools.partial(self.took, things, {}), {}, guests)

    def anew(self, start, kept, face, anew):
        links, out, takes = self.booked(start), {}, {}
        (was, before), (now, after) = self.stakes(start, links, kept, Anew(kept[0][0].time or 0)), self.stakes(start, links, kept, anew)
        own, guests = self.apart((face, before), (face, after))
        gains = {"without-friends": (own, 0)} if own else {}
        for v in {*was, *now, *gains} & set(self.board):
            (before, unsold, less), (after, fewer, more) = was.get(v, (0, 0, {})), now.get(v, (0, 0, {}))
            out[v], takes[v] = (gains.get(v, (0, 0))[0] - after + before, unsold - fewer), (more, less)
        return World("", set(), (), False, gains, out, functools.partial(self.took, {}, takes), {}, guests)

    def world(self, start, kind, links, gone, added=(), tied=True):
        follow = [e for e in links if tied and e.id in self.causes]
        kept = [(e, m) for e in links if e not in follow for m in e.moves if not gone(e, m)]
        stands = lambda e, m: bool(kept) if e in follow else not gone(e, m)
        cuts = {(e.id, i) for e in links for i, m in enumerate(e.moves) if not stands(e, m)}
        kept = [(e, m) for e in (*(e for e in links if e not in follow), *follow, *added) for m in e.moves if (e.id in {x.id for x in added} or stands(e, m))]
        lost = [touch for e in links for touch in self.touches(e, {i for name, i in cuts if name == e.id})]
        more = [touch for e in added for touch in self.touches(e)]
        verdicts, lines, (beside, mends, rests) = collections.Counter(), collections.Counter(), self.beside()
        for posts, sign in ((lost, -1), (more, 1)):
            for sums, found in zip((verdicts, lines), self.effects(posts, sign)):
                sums.update({key: amount if sums is verdicts else sign * amount for key, amount in found.items()})
        stays = any(of(m.b).element == "out" for _, m in kept)
        stakes, rest = self.stakes(start, links, kept, Anew(kept[0][0].time or 0)) if kept else ({}, Rest())
        own, guests = self.apart((self.face([(e, m) for e in links for m in e.moves]), rests.get(start, Rest())), (self.face(kept), rest))
        verdicts["without-friends"] = own + (0 if stays else mends[start])
        sold = collections.Counter(self.sold_by(added, lambda e, m: True))
        sold.subtract(self.sold_by(links, lambda e, m: not stands(e, m)))
        gains, lows, takes, order = {}, {}, {}, self.order_of_things()
        for v in {*verdicts, *sold, *stakes, *(["without-friends"] if guests else []), *(v for name, v in beside if name == start)} & set(self.board):
            books = beside[start, v].worst(order) if (start, v) in beside else (0, 0, 0, {})
            (risk, unsold, owed), (gain, price) = stakes.get(v, (0, 0, {})), (verdicts[v], sold[v])
            if (gain, price) != (0, 0):
                gains[v] = gain, price
            left = books[1] if stays else 0
            lows[v] = None if books[0] is None or left is None else (gain - risk - left + books[0], price - unsold + books[2])
            takes[v] = owed, books[3]
        things = collections.Counter()
        for posts, sign in ((lost, 1), (more, -1)):
            for c, delta, _, _, owner in posts:
                if of(c).element == "asset" and owner is None:
                    things[self.thing_of(c)] += sign * delta
        return World(kind, cuts, tuple(added), not kept, gains, lows, functools.partial(self.took, things, takes), lines, guests)

    def took(self, things, takes, v):
        out = collections.Counter()
        if self.pays(v):
            return out
        more, less = takes.get(v, ({}, {}))
        for part, sign in ((things, 1), (more, 1), (less, -1)):
            for thing, amount in part.items():
                out[thing] += sign * amount if v != "pays-debts" or thing[0] == "cash" else 0
        return out

    @functools.lru_cache(None)
    def rounds(self):
        return Rounds(self)

    def cases(self, start):
        rounds, own, out = self.rounds(), self.own_links(start), {}
        for world in rounds.worlds[start]:
            sure = self.proved(own) if world.kind in ("asserted", "no-evidence") else 0
            entries = world.adds or [e for k, e in enumerate(own) if k >= sure or any(map(told, e.moves))]
            case = out.setdefault(world.kind, Case(world.kind, list(entries), {}, {}, {}, {}))
            for at, delta in world.lines.items():
                case.lines[at] = max(case.lines.get(at, 0), abs(delta))
        if "no-clock" in out:
            way = next(i + 1 for i, (world, *_) in enumerate(rounds.ways[start]) if world.adds)
            out["no-clock"].wakes.update({v: hours for v, hours in self.verdicts_named(out["no-clock"].entries).items() if rounds.allows(start, way, v)})
        first, wide = next(iter(out.values())), rounds.left.get(start, ())
        for v in self.board:
            (low, k), (high, n), (fewer, i), (more, j) = rounds.found(start, v) if v not in wide else ((None, None),) * 4
            if v in wide:
                first.low[v], first.high[v] = (None, 0, {}), (None, 0)
            if n is not None:
                out[rounds.ways[start][n][0].kind].high[v] = max(high[1], 0), 0
            if k is not None:
                takes = rounds.tally(v, "low", {start: k + 1})[2] if low[0] else {}
                takes = trimmed(dict(sorted(((thing, amount) for thing, amount in takes.items()), key=lambda x: self.order_of_things()[x[0]])), -low[1])
                out[rounds.ways[start][k][0].kind].low[v] = low[1] if low[0] else None, 0, takes
            if i is not None:
                row = out[rounds.ways[start][i][0].kind].low
                row[v] = row.get(v, (0, 0, {}))[0], fewer, row.get(v, (0, 0, {}))[2]
            if j is not None:
                row = out[rounds.ways[start][j][0].kind].high
                row[v] = row.get(v, (0, 0))[0], more
        return list(out.values())

    @functools.lru_cache(None)
    def order_of_things(self):
        first = {}
        for c in sorted((c for c in self.book.cells if of(c).element == "asset"), key=sort_key):
            first.setdefault(self.thing_of(c), len(first))
        return first

    def stakes(self, start, links, kept, anew):
        first, out = kept[0][0], {}
        during = first in self.now.loose or first.effective > self.now.start
        def lose(v, amount, sold=0, takes=()):
            if amount or sold:
                had = out.setdefault(v, [0, 0, collections.Counter()])
                had[0] += amount
                had[1] += sold
                had[2].update(dict(takes))
        odds = self.odds(start, kept, anew)
        owed, back, soon = self.at_stake(links, kept, odds, sum(terms["gain"] for terms in anew.terms.values()))
        price, open_ = sum(paid for _, paid, _, _ in odds), sum(amount for _, amount in owed)
        upto = told_ = 0
        for key, paid, above, _ in odds:
            _, line, party, _, place, purpose = key
            upto += paid
            part = (share(min(open_, price), upto, price) if min(open_, price) else 0) - told_
            told_ += part
            for v in self.paying(purpose, place) if during else self.orders(purpose):
                lose(v, max(above, part), max(above, part) if self.pays(v) else 0)
            if part and during:
                for v in ["earned", *(["repeats"] if self.now.repeats(line) else [])]:
                    lose(v, part, 0, self.drawn(owed, part))
        lose("solvent", open_ + back, 0, self.drawn(owed, open_))
        lose("pays-debts", soon)
        bills, sales = self.unpaid_bills(links, kept)
        unpaid = sum(amount for _, amount in bills)
        lose("solvent", unpaid, 0, self.drawn(bills, unpaid))
        prices = [amount for _, amount in sales]
        for ((line, place, purpose), _), part in zip(sales, divided(min(unpaid, sum(prices)), prices)):
            for v in self.paying(purpose, place) if during else self.orders(purpose):
                lose(v, part, part if self.pays(v) else 0, self.drawn(bills, part))
            if during:
                for v in ["earned", *(["repeats"] if self.now.repeats(line) else []), *([] if self.dealt_in([m for _, m in kept], "related") else ["without-friends"])]:
                    lose(v, part, 0, self.drawn(bills, part))
        return out, Rest(sum(stays for *_, stays in odds), told_) if during else Rest()

    def odds(self, start, kept, anew):
        self.ever_sold()
        bids, out, pieces = self.ever_bids.given_back(start), [], self.pieces(self.sides_of(kept), sent_in(m for _, m in kept))[0]
        for item, terms in sorted(anew.terms.items()):
            for lines, own, more in ((("sales", "plant"), "revenue", [terms["paid"], terms["units"], terms["cost"]]), (("disposal-gains",), "revenue", [terms["gain"], 0, 0])):
                if any(more):
                    key = next((key for key in sorted(pieces) if key[3] == item and CHART[key[1]].line in lines), ("sold", head_of(lines[0], own), anew.party, item, anew.place, anew.purpose))
                    pieces[key] = [had + part for had, part in zip(pieces.get(key, [0, 0, 0]), more)]
        for key, (paid, units, cost) in sorted(pieces.items()):
            deal, offers = Deal("sold"), bids.take(key[3], anew.time, units, self.port(self.book.by_id[start], key[4]), False) if units > 0 else (0, 0, 0)
            stays = deal.release(cost, units, *offers[:2])
            deal.book(paid, units, *offers)
            out.append((key, max(paid, 0), deal.above(), stays))
        return out

    def at_stake(self, links, kept, odds, more):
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
        priced = [(paid, above) for key, paid, above, _ in odds if CHART[key[1]].line != "disposal-gains"]
        back = max(0, min(sum(above for _, above in priced) - open_, sum(paid for paid, _ in priced) - max(0, promised)))
        whole = money = more - (0 if priced else open_)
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

    def weak_doubts(self, doubt):
        groups = {}
        told = lambda case: case.low or case.high or case.wakes or any(case.lines.values())
        for start, cases in self.weighed().items():
            quiet = not any(map(told, cases))
            for case in cases:
                if not quiet and not told(case):
                    continue
                purpose = max(case.entries, key=lambda e: e.revision).at["purpose"]
                d = groups.setdefault((UNDOES.index(case.kind), purpose), doubt(case.kind, purpose=purpose))
                if quiet:
                    d.quiet[start] += case.entries
                    continue
                for v, (down, fewer, takes) in case.low.items():
                    d.push(v, down, 0)
                    d.sell(v, fewer, 0)
                    d.takes[v].update(takes)
                for v, (up, more) in case.high.items():
                    d.push(v, 0, up)
                    d.sell(v, 0, more)
                for v, hours in case.wakes.items():
                    d.wake(v, hours)
                for at, amount in case.lines.items():
                    d.touch(at, amount)
                d.saw(*case.entries)
        return [groups[k] for k in sorted(groups)]

    def sells(self, line):
        return CHART[line].code in ("revenue:goods", "revenue:service", "revenue:interest") or CHART[line].line == "disposal-gains"
