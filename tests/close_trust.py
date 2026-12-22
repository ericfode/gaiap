"""The second close on what related and unknown parties owe and hold, and on what came in shortly before the end"""

import collections
import functools
import itertools

from close_aims import SELLS
from close_deals import THINGS, divided, sent
from close_reference import BY_CODE, CHART, earning, ends, followed, good, head, line_at, of, real, share, sort_key, word

Loss = collections.namedtuple("Loss", "start whole friendly line place purpose claim amount fair owed")
Piece = collections.namedtuple("Piece", "key paid above claim", defaults=(0, None))
Rest = collections.namedtuple("Rest", "line cells amount parts")
Came = collections.namedtuple("Came", "entry amount claim thing")
GIFTS = ("revenue:support", "revenue:grant", "revenue:recovery", "revenue:gain")
PRICED = (*SELLS, "revenue:gain")
BORROWED = "liability:borrowed"


class Party:
    def __init__(self):
        self.owes, self.came, self.rests, self.bills, self.losses = collections.Counter(), collections.Counter(), [], collections.defaultdict(list), []
        self.paid = self.money = self.above = self.soon = 0
        self.after, self.used, self.failed = collections.Counter(), collections.Counter(), collections.Counter()
        self.trail, self.late, self.brought, self.backs = [], [], [], []
        self.sales, self.owing, self.spent = set(), 0, 0

    @property
    def risky(self):
        return self.owing > self.spent

    def rest(self):
        return sum(r.amount for r in self.rests)

    def owed(self, start):
        return sum(amount for _, amount in self.bills.get(start, []))

    def never_paid(self, start, most):
        part = max(0, min(most, self.owed(start) - self.used[start]))
        self.used[start] += part
        return part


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
        return self.now.end - e.effective <= self.back

    def cost_cells(self, c):
        home = self.pool_of(self.now, good(c.unit)[0], c.place, c.lot)
        cells = [x for (item, place), own in self.piles().items() for x in own if self.pool_of(self.now, item, place, x.lot) == home]
        return sorted((x for x in cells if of(x).line == "stock"), key=sort_key), self.stocked(cells)

    @functools.lru_cache(None)
    def trusted(self):
        out = collections.defaultdict(Party)
        self.what_they_owe(out)
        self.who_owes_more_than_it_paid(out)
        self.what_came_in(out)
        for deals, whole in ((self.trades(), False), (self.ever_sold(), True)):
            self.what_they_bought(out, deals, whole)
            self.what_they_promised(out, whole)
            self.what_came_back(out, whole)
            self.what_they_took_back(out, whole)
        told = {party: row for party, row in out.items() if row.paid or row.above or row.owing or any(row.owes.values())}
        return dict(sorted(told.items(), key=lambda x: (self.kind_of(x[0]) == "unknown", x[0])))

    def what_they_owe(self, out):
        less = collections.Counter()
        for c in self.book.cells:
            if of(c).code == "asset:allowance":
                less[c.lot, c.party] -= self.now.last[c]
        for o in sorted(self.opens(), key=lambda o: sort_key(o.cell)):
            c = o.cell
            if o.wrong or not self.rests_on_them(c) and o.kind != "owed-to-us":
                continue
            left = o.amount
            if o.kind == "owed-to-us":
                given_up = min(left, max(0, less[c.lot, c.party]))
                less[c.lot, c.party] -= given_up
                left -= given_up
            came = min(o.came, left)
            row, goods = out[c.party], of(c).element == "held"
            _, later, parts = oldest_first(o.parts, o.amount - left, came, left - came)
            for e, amount in [] if goods else later:
                row.after[self.book.starts[e.id]] += amount
            for e, amount in [] if goods else parts:
                row.bills[self.book.starts[e.id]].append((c, amount))
            if not self.rests_on_them(c):
                continue
            cells, units = self.cost_cells(c) if goods else ([c], 1)
            cost = sum(self.now.last[x] for x in cells)
            worth = (lambda amount: share(cost, amount, units)) if goods else (lambda amount: amount)
            line = "stock" if goods else of(c).line
            row.owes[line] += worth(left)
            row.came[line] += worth(left) - worth(left - came)
            row.trail += parts
            if worth(left - came):
                done = [0, *itertools.accumulate(amount for _, amount in parts)]
                upto = lambda k: share(worth(left - came), done[k], left - came) if done[k] else 0
                row.rests.append(Rest(line, cells, worth(left - came), [(e, upto(k + 1) - upto(k)) for k, (e, _) in enumerate(parts)]))

    def buyer(self, e, c):
        if of(c).code in PRICED:
            party = c.party or e.at["party"]
        elif of(c).line in ("stock", "plant", "rights") and not of(c).contra:
            party = e.at["party"]
        else:
            return None
        return party if party and self.kind_of(party) == "independent" else None

    def beyond_doubt(self):
        twice = {self.book.starts[e.id] for e in self.twins()}
        for e in (*self.now.loose, *self.now.all, *self.now.later):
            if e.proven and self.book.starts[e.id] not in twice:
                yield from ((e, c, d, other) for m in e.moves if m.basis != "asserted" for (c, d), other in zip(ends(m), (m.b, m.a)))

    @functools.lru_cache(None)
    def ever_paid(self):
        deals, out = collections.Counter(), collections.Counter()
        bills = {other: self.buyer(e, c) for e, c, _, other in self.beyond_doubt() if self.kind(other) == "owed-to-us" and self.buyer(e, c)}
        for e, c, d, other in self.beyond_doubt():
            raised = c in bills and self.buyer(e, other)
            party = bills.get(c) or self.buyer(e, c)
            if party and not raised and self.solid(other) and of(other).code != BORROWED:
                deals[self.book.starts[e.id], party] -= d
        for (_, party), amount in deals.items():
            out[party] += max(0, amount)
        return out

    def took_for_it(self, start, party):
        steps = [(e, c, other) for e in self.deals(self.now)[start] for m in e.moves for c, other in ((m.a, m.b), (m.b, m.a))]
        return any(self.kind(other) == "owed-to-us" and other.party == party and (of(c).code == BORROWED or self.buyer(e, c) == party) for e, c, other in steps)

    def who_owes_more_than_it_paid(self, out):
        for party, row in out.items():
            if self.kind_of(party) == "independent":
                row.sales = {start for start in row.bills if self.took_for_it(start, party)}
                row.owing, row.spent = sum(map(row.owed, row.sales)), self.ever_paid()[party]
        for o in sorted(self.opens(), key=lambda o: sort_key(o.cell)):
            row = out.get(o.cell.party)
            if o.wrong or o.kind != "owed-to-us" or not row or not row.risky:
                continue
            left = o.amount - self.given_up(o)
            came = min(o.came, left)
            _, later, parts = ([(e, amount) for e, amount in some if self.book.starts[e.id] in row.sales] for some in oldest_first(o.parts, o.amount - left, came, left - came))
            rest, line = sum(amount for _, amount in parts), of(o.cell).line
            if rest:
                row.owes[line] += rest + sum(amount for _, amount in later)
                row.came[line] += sum(amount for _, amount in later)
                row.trail += parts
                row.rests.append(Rest(line, [o.cell], rest, parts))

    def given_up(self, claim):
        less = -sum(self.now.last[c] for c in self.book.cells if of(c).code == "asset:allowance" and (c.lot, c.party) == (claim.cell.lot, claim.cell.party))
        for o in sorted(self.opens(), key=lambda o: sort_key(o.cell)):
            if o.wrong or o.kind != "owed-to-us" or (o.cell.lot, o.cell.party) != (claim.cell.lot, claim.cell.party):
                continue
            part = min(o.amount, max(0, less))
            if o.cell == claim.cell:
                return part
            less -= part

    def at_risk(self, row, party):
        return sorted(row.bills) if self.outside(party) else sorted(row.sales) if row.risky else []

    def sold_as(self, c, links):
        if of(c).code in PRICED:
            return head(c)
        return line_at("disposal-gains") if of(c).line == "plant" and not of(c).contra and c.item not in sent(links) else None

    def sold_at(self, e, c):
        return (c.place, c.purpose) if earning(c) else (c.place or e.at["place"], c.purpose or e.at["purpose"])

    def unpaid_bills(self, links, kept):
        theirs = lambda c: self.kind(c) == "owed-to-us" and self.trusted().get(c.party, Party()).risky
        then, now, sums = collections.Counter(), collections.Counter(), collections.Counter()
        for told, moves in ((then, kept), (now, [(e, m) for e in links for m in e.moves])):
            for _, m in moves:
                for c, d in ends(m):
                    told[c] += d if theirs(c) else 0
        for e, m in kept:
            for (c, d), other in zip(ends(m), (m.b, m.a)):
                line = self.sold_as(c, [e for e, _ in kept]) if theirs(other) else None
                if line is not None:
                    sums[line, *self.sold_at(e, c)] -= d
        owed = [(c, max(0, min(then[c], self.now.last[c] + then[c] - now[c]))) for c in sorted((c for c in (then | now) if theirs(c)), key=sort_key)]
        return [(c, amount) for c, amount in owed if amount], [(key, amount) for key, amount in sorted(sums.items()) if amount > 0]

    def gift_of(self, e, c, other):
        thing = of(other).line in THINGS
        if of(other).element == "equity" or earning(other):
            return []
        if of(c).line == "rights":
            return [e.at["party"]] if e.at["party"] not in ("", None, c.party) and self.outside(e.at["party"]) and not thing else []
        if of(c).code not in GIFTS or not self.outside(c.party) or thing and not c.party:
            return []
        return [] if of(c).code == "revenue:gain" and self.sold_with(e, c) else [c.party]

    def sold_with(self, e, gain):
        ships = [c for x in self.deals(self.now)[self.book.starts[e.id]] for m in x.moves for c, other in ((m.a, m.b), (m.b, m.a)) if self.handed(c, other)]
        return any(c.lot == gain.lot if gain.lot else not c.lot and good(c.unit)[0] == gain.item for c in ships)

    def what_came_in(self, out):
        levels, steps, lent = {}, [], self.lent()
        for e in filter(self.lately, self.now.all):
            for m in e.moves:
                for (c, d), other in zip(ends(m), (m.b, m.a)):
                    capital = of(other).element != "equity" and (of(c).code == "equity:contributed" or of(c).code == "equity:distributed" and d > 0)
                    steps += [(e, d, other, free, party) for free, party in [(True, p) for p in self.gift_of(e, c, other)] or [(False, c.party)] * capital]
        for e, d, other, free, party in sorted(steps, key=lambda step: (step[0].effective, step[1] > 0)):
            whole, money, seen = levels.get((free, party), (0, 0, []))
            thing = of(other).line in THINGS
            seen = seen + [Came(e, -d, self.book.starts[e.id] if self.kind(other) == "owed-to-us" else lent.get(other), other if thing else None)] if d < 0 else seen
            levels[free, party] = max(0, whole - d), money if thing else max(0, money - d), seen if whole - d > 0 else []
        for free, party in sorted(levels, key=lambda key: (key[0], key[1] or "")):
            whole, money, seen = levels[free, party]
            if not whole:
                continue
            row, promised = out[party], collections.Counter()
            for came in seen:
                if came.claim:
                    promised[came.claim] += came.amount
            open_, later, unpaid = 0, 0, {}
            for start in sorted(promised, key=lambda start: self.book.by_id[start].key()):
                part = unpaid[start] = row.never_paid(start, promised[start])
                open_ += part
                later += min(row.after[start], promised[start] - part)
            stays, cash = max(0, whole - open_), max(0, min(whole, money) - open_ - later)
            if not stays:
                continue
            if free:
                row.above, row.soon = row.above + stays, row.soon + cash
            else:
                row.paid, row.money = stays, cash
            left, coin = stays, cash
            for came in reversed(seen):
                part = min(unpaid.get(came.claim, 0), came.amount)
                if part:
                    unpaid[came.claim] -= part
                back = min(left, came.amount - part)
                soon = 0 if came.thing else min(back, coin)
                left, coin = left - back, coin - soon
                if back:
                    row.backs.append((self.book.starts[came.entry.id], back, soon))
            things = min(stays, max(0, whole - money))
            for came in seen:
                row.trail.append((came.entry, came.amount))
                row.late.append(came.entry)
                if came.thing and min(things, came.amount):
                    row.brought.append((came.thing, min(things, came.amount)))
                    things -= min(things, came.amount)

    def what_they_bought(self, out, deals, whole):
        bills = collections.defaultdict(list)
        for key in sorted(key for key in deals if CHART[key[1]].line != "disposal-gains"):
            for start, paid, above, _ in deals[key].bills:
                line = line_at("disposal-gains") if CHART[key[1]].line == "plant" else key[1]
                bills[key[2], start].append(Piece((line, key[4], key[5]), max(0, paid), max(0, above)))
        for (party, start), pieces in sorted(bills.items()):
            price, first = sum(piece.paid for piece in pieces), self.book.by_id[start]
            if party in out:
                self.brings_nothing(out[party], start, whole, min(out[party].owed(start), price), pieces)
            if whole == (first.effective > self.now.start):
                continue
            open_, later = (out[party].owed(start) - out[party].used[start], out[party].after[start]) if party in out else (0, 0)
            above, before = max(0, sum(piece.above for piece in pieces) - open_), self.arrived(party, start, price)
            back = min(above, before + later)
            if back > 0:
                out[party].above += back
                out[party].soon += min(above, before)
                out[party].backs.append((start, back, min(above, before)))
                out[party].trail.append((first, back))
                out[party].late.append(first)

    def brings_nothing(self, row, start, whole, lost, pieces):
        done = told = 0
        for (line, place, purpose), paid, above, claim in pieces:
            done += paid
            part = (share(lost, done, sum(piece.paid for piece in pieces)) if lost else 0) - told
            told += part
            if part:
                row.losses.append(Loss(start, whole, self.friendly(self.book.by_id[start]), line, place, purpose, claim or (place, purpose), part, max(0, part - above), row.bills[start]))
        row.failed[whole, start] += lost

    def what_they_promised(self, out, whole):
        for party, row in out.items():
            for start in self.at_risk(row, party):
                left, sums, won = row.owed(start) - row.failed[whole, start], collections.Counter(), collections.Counter()
                if left <= 0 or not whole and self.book.by_id[start].effective <= self.now.start:
                    continue
                links = self.deals(self.now)[start]
                for e in links:
                    for m in e.moves:
                        for (c, d), other in zip(ends(m), (m.b, m.a)):
                            if self.kind(other) != "owed-to-us" or other.party != party:
                                continue
                            if row.risky and self.sold_as(c, links) is not None:
                                sums[self.sold_as(c, links), *self.sold_at(e, c)] -= d
                            elif not row.risky and earning(c) and self.gift_of(e, c, other):
                                sums[head(c), c.place, c.purpose] -= d
                                won[head(c), c.place, c.purpose] -= d if of(c).code == "revenue:gain" and c.item in sent(links) else 0
                pieces = [Piece(key, amount, won[key]) for key, amount in sorted(sums.items()) if amount > 0]
                self.brings_nothing(row, start, whole, min(left, sum(piece.paid for piece in pieces)), pieces)

    def what_they_took_back(self, out, whole):
        for party, row in out.items():
            for start in self.at_risk(row, party):
                left, sums = row.owed(start) - row.failed[whole, start], collections.Counter()
                if left <= 0 or not whole and self.book.by_id[start].effective <= self.now.start:
                    continue
                links = self.deals(self.now)[start]
                for e in links:
                    for m in e.moves:
                        for (c, d), other in zip(ends(m), (m.b, m.a)):
                            thing = of(c).line == "rights" or of(c).line in ("stock", "plant") and c.item in sent(links)
                            if thing and not of(c).contra and self.kind(other) == "owed-to-us" and other.party == party:
                                sums[line_at("uncollectible"), c.place or e.at["place"], c.purpose or e.at["purpose"]] -= d
                pieces = [Piece(key, amount) for key, amount in sorted(sums.items()) if amount > 0]
                self.brings_nothing(row, start, whole, min(left, sum(piece.paid for piece in pieces)), pieces)

    def lent(self):
        return {m.a: self.book.starts[e.id] for e in self.now.all for m in e.moves if of(m.a).code == "liability:borrowed" and self.kind(m.b) == "owed-to-us"}

    @functools.lru_cache(None)
    def repaid(self):
        settled, gave_up = collections.Counter(), collections.defaultdict(list)
        for e in self.now.all:
            for m in e.moves:
                if of(m.b).code == "liability:borrowed" and of(m.a).code == "revenue:gain":
                    gave_up[m.b].append((m.a, m.amount))
                elif of(m.b).code == "liability:borrowed" and of(m.a).element != "equity":
                    settled[m.b] += m.amount
        return settled, gave_up

    def what_came_back(self, out, whole):
        settled, gave_up = self.repaid()
        for party, row in out.items():
            for start in self.at_risk(row, party):
                left, raised, sums = row.owed(start) - row.failed[whole, start], collections.Counter(), collections.Counter()
                if left <= 0 or not whole and self.book.by_id[start].effective <= self.now.start:
                    continue
                ours = lambda c: self.kind(c) == "owed-to-us" and c.party == party
                for e in self.deals(self.now)[start]:
                    for m in e.moves:
                        if of(m.a).code == "liability:borrowed" and ours(m.b):
                            raised[m.a] += m.amount
                        if ours(m.a) and of(m.b).element == "revenue":
                            sums[line_at("uncollectible"), m.b.place, m.b.purpose] += m.amount
                at = self.book.by_id[start].at
                sold = sorted(sums.items()) or [((line_at("uncollectible"), at["place"], at["purpose"]), 1)]
                weights = [amount for _, amount in sold]
                gains = [Piece((head(gain), gain.place, gain.purpose), part, 0 if row.risky else part, key[1:]) for c in sorted(raised, key=sort_key) for gain, amount in gave_up.get(c, ())
                         for (key, _), part in zip(sold, divided(amount, weights))]
                unpaid = min(left, sum(piece.paid for piece in gains))
                if unpaid:
                    self.brings_nothing(row, start, whole, unpaid, gains)
                kept = sum(max(0, min(settled[c], amount - sum(part for _, part in gave_up.get(c, ())))) for c, amount in raised.items())
                if min(left - unpaid, kept) > 0:
                    self.brings_nothing(row, start, whole, min(left - unpaid, kept), [Piece(key, amount) for key, amount in sold])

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
                    sums = unpaid.setdefault((x.line, x.place, x.purpose, *x.claim), [0, 0])
                    sums[0] += x.amount
                    sums[1] += x.fair
            order = lambda line: BY_CODE["asset:stock"].at if line == "stock" else line_at(line)
            out.append({"party": word(party), "kind": self.kind_of(party),
                        "owes": [{"line": line, "amount": str(row.owes[line]), "came": str(row.came[line])} for line in sorted(row.owes, key=order) if row.owes[line]], "rest": str(row.rest()),
                        "unpaid": [{"line": CHART[at].line, "place": word(place), "purpose": word(purpose), "claimPlace": word(spot), "claimPurpose": word(aim), "amount": str(amount), "fair": str(fair)}
                                   for (at, place, purpose, spot, aim), (amount, fair) in sorted(unpaid.items())],
                        "owesForSales": str(row.owing) if self.kind_of(party) == "independent" else None, "paidForSales": str(row.spent) if self.kind_of(party) == "independent" else None,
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

    def claimed_by(self, x):
        place, purpose = x.claim
        return [v for v in (self.orders(purpose) if x.whole else self.steady(purpose, place)) if v not in self.paying(x.purpose, x.place)]

    def may_never_come(self, d, row):
        for r in row.rests:
            self.give(d, "solvent", r.amount, self.in_things(r.cells, r.amount))
            d.touch(line_at(r.line), r.amount)
            d.saw(*(e for e, _ in r.parts))
        for x in row.losses:
            for v in self.orders(x.purpose) if x.whole else self.steady(x.purpose, x.place):
                self.give(d, v, x.fair, self.drawn(x.owed, x.fair))
                d.sell(v, x.fair if self.pays(v) and (CHART[x.line].code in SELLS or CHART[x.line].line == "disposal-gains") else 0, 0)
            for v in self.claimed_by(x):
                self.give(d, v, x.amount, self.drawn(x.owed, x.amount))
            if not x.whole:
                for v in ["earned", *(["repeats"] if self.now.repeats(x.line) else []), *(["without-friends"] if d.kind == "outsider-owes" and not x.friendly else [])]:
                    self.give(d, v, x.amount, self.drawn(x.owed, x.amount))
                d.touch(x.line, x.fair if d.kind == "unknown-party" else x.amount)

    def may_go_back(self, d, row):
        there = collections.Counter()
        for c, amount in row.brought:
            thing = self.thing_of(c)
            there[thing] = min(self.held(thing), there[thing] + amount)
        self.give(d, "solvent", row.paid + row.above, +there)
        d.push("pays-debts", -row.money - row.soon, 0)
        d.touch(line_at("contributed"), row.paid)
        d.touch(line_at("borrowings"), row.paid + row.above)
        d.saw(*row.late)
