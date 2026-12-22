"""The second close on whose goods were lost, and on entries that name no purpose"""

import collections
import functools

from close_reference import LEAVES, MONEY, earning, ends, good, head, is_cash, is_open, is_write_off, of, real

HOMES = ("stock", "work-in-progress", "plant", "rights")
LOST = ("casualties", "impairment", "uncollectible", "idle-capacity", "waste")
Touch = collections.namedtuple("Touch", "cell delta during friendly owner", defaults=(None,))


class Pot:
    def __init__(self):
        self.parts = {}

    def add(self, owner, amount):
        self.parts[owner] = self.parts.get(owner, 0) + amount
        if not self.parts[owner]:
            del self.parts[owner]

    def share(self, amount):
        whole, reached, given, out = sum(self.parts.values()), 0, 0, Pot()
        for owner, part in sorted(self.parts.items(), key=lambda x: (not x[0], x[0])) if whole > 0 else ():
            reached += part
            upto = (2 * reached * amount + whole) // (2 * whole)
            out.add(owner, upto - given)
            given = upto
        return out.parts

    def take(self, amount):
        found = min(amount, sum(self.parts.values()))
        out = Pot()
        for owner, part in self.share(found).items():
            self.add(owner, -part)
            out.add(owner, part)
        out.add("", amount - found)
        return out.parts

    def fetch(self, owner, amount):
        first, out = min(self.parts.get(owner, 0), amount), Pot()
        out.add(owner, first)
        self.add(owner, -first)
        for name, part in self.take(amount - first).items():
            out.add(name, part)
        return out.parts


class Origin:
    def __init__(self, close, look):
        self.close, self.look = close, look
        self.pots, self.stood, self.harm = (collections.defaultdict(Pot) for _ in range(3))
        self.unknown, self.shares, self.gave, self.ended = {}, collections.defaultdict(list), collections.Counter(), set()
        self.owners = self.founders()
        for e in sorted(look.all, key=lambda e: (e.effective, self.turn(e))):
            for i, m in enumerate(e.moves):
                if of(m.a).element in MONEY and m.a.unit == "cr":
                    self.follow(e, i, m)
            for i, m in enumerate(e.moves):
                for c, d in ends(m):
                    if of(c).line == "recoveries" and not c.purpose:
                        self.return_to(e, i, m, c, d)

    def home(self, c):
        cls = of(c)
        return (cls.line, c.item, "" if c.lot else c.place, c.lot) if cls.element == "asset" and cls.line in HOMES else None

    def founders(self):
        first, out = {}, {}
        for e in self.look.all:
            if all(of(m.b).element in ("time", "operator", "outcome") for m in e.moves):
                continue
            for m in e.moves:
                for lot in {m.a.lot, m.b.lot, e.at["lot"]} - {""}:
                    if first.setdefault(lot, e.effective) == e.effective:
                        out[lot] = out.get(lot) or self.named(e, m)
        return out

    def named(self, e, m):
        return m.b.purpose or m.a.purpose or e.at["purpose"]

    def turn(self, e):
        if e.corrects:
            return 4
        homes = [(self.home(m.a), self.home(m.b)) for m in e.moves]
        if any(b and not a for a, b in homes):
            return 0
        work = lambda home: bool(home) and home[0] == "work-in-progress"
        return 1 if any(work(b) for _, b in homes) else 2 if any(work(a) for a, _ in homes) else 3

    def is_end(self, c):
        return of(c).element == "expense" or is_open(c)

    def follow(self, e, i, m):
        a, b, lessens = self.home(m.a), self.home(m.b), of(m.b).contra
        if a and a == b:
            if lessens and not of(m.a).contra:
                self.pots[a].take(m.amount)
            return
        parts, during = self.leave(e, m), e in self.look.during
        if a and self.is_end(m.b):
            self.ended |= {owner for owner, part in parts.items() if owner and part > 0 and during}
            if of(m.b).line not in LOST and not is_open(m.b):
                self.pass_on(parts, self.named(e, m), during, 1)
        if b and self.is_end(m.a) and of(m.a).line not in LOST and not is_open(m.a):
            self.pass_on(parts, self.named(e, m), during, -1)
        if b and not lessens:
            whole = "" if b[0] == "stock" else self.owners.get(m.b.lot, "")
            if not whole and a and a[0] == b[0] == "stock" and m.a.item != m.b.item:
                whole = self.named(e, m)
            if whole:
                self.pass_on(parts, whole, during, 1)
            for owner, part in ({whole: m.amount} if whole else parts).items():
                self.pots[b].add(owner, part)
        if self.is_end(m.a):
            self.note(e, i, m, m.a, {owner: -part for owner, part in parts.items()})
        if self.is_end(m.b):
            for owner, part in parts.items():
                self.stood[m.b].add(owner, part)
            if is_open(m.b) and not m.clears:
                self.unknown[f"{e.id}:{i}"] = pot = Pot()
                for owner, part in parts.items():
                    pot.add(owner, part)
            self.note(e, i, m, m.b, parts)

    def pass_on(self, parts, taker, during, sign, unit="cr"):
        self.gave.update({(owner, taker, during, unit): sign * part for owner, part in parts.items() if owner and part > 0 and owner != taker})

    def goes_home(self, e, m):
        moves = [x for x in e.moves if x.a.unit == f"item:{m.a.item}"]
        came = lambda c: of(c).code in ("in:bought", "in:given")
        units = sum(x.amount * (came(x.b) - came(x.a)) for x in moves if "held" in (of(x.a).element, of(x.b).element))
        gift = of(m.b).code in ("expense:aid", "equity:distributed")
        return units > 0 and (of(m.b).code == "expense:other" or gift and not any(of(x.b).code == "out:given" for x in moves))

    def leave(self, e, m):
        home, own = self.home(m.a), self.named(e, m)
        if self.is_end(m.a):
            root = self.unknown.get(m.clears) if is_open(m.a) and m.clears else None
            return (self.stood[m.a] if root is None else root).take(m.amount)
        if home and of(m.a).contra:
            pot = self.pots[home]
            known = pot.share(min(m.amount, sum(pot.parts.values())))
            out = Pot()
            for owner, part in [*known.items(), ("", m.amount - sum(known.values()))]:
                out.add(owner, part)
            return out.parts
        if home:
            pot, out = self.pots[home], Pot()
            back = (self.home(m.b) is None and not self.is_end(m.b)) or self.goes_home(e, m)
            return pot.fetch(own, m.amount) if back else pot.take(m.amount)
        lots = [self.owners[lot] for lot in (m.a.lot, m.b.lot, e.at["lot"]) if self.owners.get(lot)]
        founder = lots[0] if lots else ""
        return {founder if self.is_end(m.b) or not own else own: m.amount}

    def note(self, e, i, m, c, parts):
        other = m.a if c == m.b else m.b
        lost = of(c).line in LOST
        if lost:
            for key in (("lot", c.lot or other.lot), ("item", c.item or other.item)):
                for owner, part in parts.items():
                    if key[1]:
                        self.harm[key].add(c.purpose or owner, part)
        if lost or not c.purpose:
            self.share_out(e, i, c, parts)

    def share_out(self, e, i, c, parts):
        parts = {owner: part for owner, part in parts.items() if owner and part}
        if parts:
            self.shares[e.id, i].append((c, parts))

    def return_to(self, e, i, m, c, d):
        other = m.a if c == m.b else m.b
        for key in (("lot", c.lot or other.lot or e.at["lot"]), ("item", c.item or other.item or e.at["item"])):
            borne = Pot()
            for owner, part in self.harm[key].parts.items() if key[1] else ():
                borne.add(owner, max(part, 0))
            if borne.parts:
                self.share_out(e, i, c, {owner: part if d > 0 else -part for owner, part in borne.share(abs(d)).items()})
                return


def carried(c):
    return not c.purpose and (of(c).line in LOST or of(c).line == "recoveries")


class Owning:
    @functools.lru_cache(None)
    def origin(self, look):
        return Origin(self, look)

    def shares_of(self, look, e, i):
        return self.origin(look).shares.get((e.id, i), ())

    def touches(self, e, wanted=None):
        during, friendly = e in self.now.loose or e.effective > self.now.start, self.friendly(e)
        for i, m in enumerate(e.moves):
            if wanted is None or i in wanted:
                yield from (Touch(c, d, during, friendly) for c, d in ends(m))
                yield from (Touch(c, part, during, friendly, owner) for c, parts in self.shares_of(self.now, e, i) if carried(c) for owner, part in parts.items())

    @functools.lru_cache(None)
    def passed_on(self, look, name, ever=False, own=False):
        out = []
        for e in look.all if ever else look.during:
            for i, _ in enumerate(e.moves):
                for c, parts in self.shares_of(look, e, i):
                    mine = [part for owner, part in parts.items() if (name == owner if own else name in self.up("purpose", owner))]
                    if carried(c) and (mine or name is None):
                        out.append((e, c, sum(mine) if name else -sum(parts.values())))
        return out

    def carried_over(self, look, name, ever=False, own=False):
        sums = collections.Counter()
        for _, c, amount in self.passed_on(look, name, ever, own):
            sums[of(c).element] -= amount
        return sums["revenue"], sums["expense"]

    @functools.lru_cache(None)
    def elsewhere(self, name, ever=False):
        total = 0
        for e in self.now.all if ever else self.now.during:
            for i, _ in enumerate(e.moves):
                for c, parts in self.shares_of(self.now, e, i):
                    if c.purpose and of(c).line in LOST and name and name not in self.up("purpose", c.purpose):
                        total += sum(part for owner, part in parts.items() if name in self.up("purpose", owner))
        return max(total, 0)

    def blamed(self, thing, amount):
        homes = dict.fromkeys(self.origin(self.now).home(c) for c in self.book.cells if of(c).element == "asset" and self.thing_of(c) == thing)
        lies = Pot()
        for home in homes:
            for owner, part in self.origin(self.now).pots[home].parts.items() if home else ():
                lies.add(owner, part)
        return self.paid_by(lies.share(amount))

    def paid_by(self, parts):
        out = collections.Counter()
        for owner, part in parts.items():
            for name in self.up("purpose", owner):
                if name and part:
                    out[name] += part
        return out

    @functools.lru_cache(None)
    def keeper(self, c):
        pilots = {p["id"] for p in self.p.get("parties", []) if p["kind"] == "member"} | {name for e in self.now.all for name in self.signatures(e)}
        holds = is_cash(c) or of(c).line in ("stock", "work-in-progress", "plant") or of(c).element == "held"
        return next((name for name in self.up("place", c.place) if name in pilots), None) if holds else None

    def signatures(self, e):
        return {name for name in (e.at["actor"], *(c.actor for m in e.moves for c in (m.a, m.b))) if name}

    def only_looks(self, m):
        codes, held = {of(c).code for c in (m.a, m.b)}, any(of(c).element in ("asset", "held") for c in (m.a, m.b))
        return held and codes & {"equity:unidentified", "in:found", "out:missing"} or codes & {"expense:shrinkage", "expense:credit"} or any(map(is_write_off, (m.a, m.b)))

    def who(self, e, m):
        if self.only_looks(m):
            return self.keeper(m.a) or self.keeper(m.b)
        if self.signatures(e):
            return m.b.actor or m.a.actor or e.at["actor"] or None
        keepers = {self.keeper(x.a) for x in e.moves} - {None}
        return next(iter(keepers)) if len(keepers) == 1 else self.keeper(m.a)

    @functools.lru_cache(None)
    def began(self, name):
        about = lambda purpose: purpose and name in self.up("purpose", purpose)
        first = next((e.effective for e in self.now.all if about(e.at["purpose"]) or e.touches(lambda c: about(c.purpose))), None)
        approved = [int(r["effectiveMs"]) for p in self.listed("purpose") if about(p["id"]) for r in p["revisions"] if r["status"] == "active" and int(r["admittedMs"]) <= self.now.known]
        return first if first is None else min([first, *approved])

    def judged_since(self, name):
        return self.began(name) if self.lives(name) else None

    def judged(self, name):
        return self.now.all if self.lives(name) else self.now.during

    @functools.lru_cache(None)
    def crew(self, name):
        return {self.who(e, m) for e in self.judged(name) for m in e.moves for purpose in (m.a.purpose, m.b.purpose, e.at["purpose"]) if purpose and name in self.up("purpose", purpose)} - {None}

    def teams(self, who, time):
        return [p["id"] for p in self.listed("purpose") if who in self.crew(p["id"]) and (not self.lives(p["id"]) or self.judged_since(p["id"]) <= time)]

    def dear_part(self, name, start):
        whole = self.lives(name)
        price = sum(bill[2] for key, deal in (self.ever_sold() if whole else self.trades()).items() if not key[5] for bill in deal.bills if bill[0] == start)
        unpaid = sum(x.fair for row in self.trusted().values() for x in row.losses if (x.start, x.whole, x.purpose) == (start, whole, ""))
        cheap = sum(amount for key, row in self.favored(self.now).items() if not key[3] and (whole or not key[5]) for e, amount in row[3] if self.book.starts[e.id] == start)
        return price + unpaid + cheap

    def nameless_doubts(self, doubt):
        out, exits = {}, self.bare_exits()
        nameless = lambda c: not c.purpose and (earning(c) or of(c).code == "outcome:achieved")
        chains = [(start, links) for start, links in ((start, self.booked(start)) for start in self.chains) if start in exits or any(e.touches(nameless) for e in links)]
        for name in (p["id"] for p in self.listed("purpose")):
            since, judged = self.judged_since(name), self.judged(name)
            for start, links in chains:
                if since is not None and self.book.by_id[start].effective < since:
                    continue
                for unit, effect, above, sold, bag in self.meant_for(name, [e for e in links if e in judged], nameless, start, [row for row in exits.get(start, ()) if row.e in judged]):
                    verdict = f"pays:purpose:{name}" if unit == "cr" else f"reached:{name}:{unit[7:]}"
                    cost = self.ladder.cost(verdict, bag)
                    low, high = None if cost is None else min(effect - above - cost, 0), max(effect, 0)
                    if (low != 0 or high or sold) and verdict in self.board:
                        self.ladder.take(verdict, bag if low != 0 else {})
                        d = out.setdefault(verdict, doubt("no-purpose", unit, purpose=name))
                        d.amount += max(high, -(low or 0))
                        d.push(verdict, low, high)
                        d.sell(verdict, max(-sold, 0), max(sold, 0))
                        d.inputs.update(bag)
                        d.saw(*links)
        for d in out.values():
            d.inputs = {item: units for item, units in d.inputs.items() if units > 0}
        rank = {p["id"]: i for i, p in enumerate(self.listed("purpose"))}
        return sorted(out.values(), key=lambda d: (rank[d.about["purpose"]], d.unit != "cr", d.unit))

    def meant_for(self, name, links, nameless, start, exits):
        ours, whole, cost, drawn, results, sold, left, brought = None, 0, 0, 0, collections.Counter(), [0, 0], 0, 0
        about = lambda purpose: purpose and name in self.up("purpose", purpose)
        took, bags = self.passing(self.now).took, [collections.Counter(), collections.Counter()]
        for row in exits:
            e, m = self.book.move(row.by)
            bags[1].update(self.borne(took.get(row.by, {}), row.bag)[name])
            if about(e.at["purpose"]) or self.who(e, m) in self.crew(name):
                ours = ours or 0
                bags[0].update(row.bag)
        for e in links:
            for i, m in enumerate(e.moves):
                mine = about(e.at["purpose"]) or self.who(e, m) in self.crew(name)
                for purpose, price in self.sold_in(e, i):
                    if not purpose:
                        sold = [sold[0] + price, sold[1] + (price if mine else 0)]
                for c, d in ends(m):
                    if not c.purpose and of(c).code in LEAVES and of(c).code != "out:lost" and good(c.unit) and real(c):
                        left += d
                        brought += (1 if d > 0 else -1) * sum(part for owner, part in took.get((e.id, i), {}).items() if about(owner))
                    if not nameless(c):
                        continue
                    if not earning(c):
                        results[c.unit] += d if mine else 0
                        continue
                    shares = [parts for cell, parts in self.shares_of(self.now, e, i) if cell == c]
                    if self.origin(self.now).home(m.a if c == m.b else m.b) and not (carried(c) and shares):
                        cost += d
                    if carried(c):
                        d -= sum(part for parts in shares for part in parts.values())
                    else:
                        drawn += sum(part for parts in shares for owner, part in parts.items() if about(owner))
                    whole -= d
                    ours = (ours or 0) - d if mine else ours
        above = self.dear_part(name, start)
        part, base = (drawn, cost) if cost else (brought, left)
        near = lambda sum_: (2 * abs(sum_ * part) + abs(base)) // (2 * abs(base)) * (1 if (sum_ * part > 0) == (base > 0) else -1) if base else 0
        if ours is not None:
            yield "cr", ours, above, sold[1], bags[0]
        elif base and part or any(bags[1].values()):
            yield "cr", near(whole), near(above), near(sold[0]), bags[1]
        yield from ((unit, amount, 0, 0, {}) for unit, amount in results.items() if amount)
