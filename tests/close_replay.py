"""The second close on pools worked out again: what each unit costs if an entry is not there, or stands at another moment"""

import collections

from close_deals import goes, signed
from close_origins import Pot, carried
from close_reference import MONEY, good, is_open, of, share

RIDES, MAKES, POURS = ("held:transit", "held:away"), ("in:made", "in:mined", "in:salvaged", "in:looted"), ("out:used", "out:spent")
Row = collections.namedtuple("Row", "at entry index move amount")
Leg = collections.namedtuple("Leg", "row booked cost parts tags", defaults=(0, 0, {}, {}))
Came = collections.namedtuple("Came", "home units cost owner tags backs")
Parting = collections.namedtuple("Parting", "key home start units back price cells own who mixed")

money = lambda c: c.unit == "cr" and of(c).element in MONEY
blank = lambda c: bool(good(c.unit)) and good(c.unit)[1]
crafts = lambda m: of(m.a).code in MAKES and not m.a.lot
work = lambda home: home is not None and home[0] == "work"


def amounts(rows):
    return sum(row.amount for row in rows)


def told(c):
    return c.item if money(c) else (good(c.unit) or ("",))[0]


def added(tags, more, sign=1):
    for key, units in more.items():
        tags[key] = tags.get(key, 0) + sign * units
        if not tags[key]:
            del tags[key]


def taken(tags, units, whole):
    out = {key: signed(amount, units, whole) for key, amount in tags.items()} if units > 0 and whole > 0 else {}
    out = {key: amount for key, amount in out.items() if amount}
    added(tags, out, -1)
    return out


def favors(bag):
    return {("blind" if name else "favor", name, ""): amount for name, amount in bag.items() if amount}


def drawn(pot, amount, first=None):
    return {owner: part for owner, part in (pot.take(amount) if first is None else pot.fetch(first, amount)).items() if part}


def split(amount, weights):
    whole, upto, before, out = sum(weights), 0, 0, []
    for weight in weights:
        upto += weight
        reached = amount if upto == whole else share(amount, upto, whole)
        out.append(reached - before if whole else 0)
        before = reached
    return out


def let_go(cost, steps):
    left, out = sum(units for _, units in steps), collections.Counter()
    for way, units in steps:
        part = cost if units >= left else share(cost, units, left)
        out[way] += part
        cost, left = cost - part, left - units
    return out


class Pool:
    def __init__(self):
        self.units, self.pot, self.tags, self.fed = 0, Pot(), {}, False

    def cost(self):
        return max(0, sum(self.pot.parts.values()))

    def rule(self, back, price, units, paid):
        gone = 0 if back <= 0 else self.cost() if back >= self.units else min(price, self.cost())
        cost, held = self.cost() - gone, self.units - back
        if not units:
            return 0 if back else min(paid, cost), gone
        return 0 if held <= 0 else cost if units >= held else share(cost, units, held), gone

    def send(self, name, units, own):
        stays, held = max(0, self.units - units), self.units
        bare = {key: amount for key, amount in self.tags.items() if key[:2] == ("bare", name)}
        rest = {key: amount for key, amount in self.tags.items() if key[0] == "bare" and key not in bare}
        marks = {key: amount for key, amount in self.tags.items() if key[0] != "bare"}
        every = sum(bare.values())
        taken(bare, every - stays, every)
        taken(rest, units, held)
        added(marks, own or {}, -1)
        self.units, self.tags = stays, {**bare, **rest, **(marks if stays else {})}
        return {} if stays or own is None else marks

    def add(self, units, parts, tags):
        self.units += units
        for owner, part in parts.items():
            self.pot.add(owner, part)
        added(self.tags, tags)


class Deck:
    def __init__(self, close, watched):
        self.close, self.entries, self.watched = close, close.book.entries, watched
        self.at = {e.id: i for i, e in enumerate(self.entries)}
        self.owners, self.gifts = close.origin(close.now).owners, close.gifts(close.now)
        cells = close.book.cells
        self.own = {(c.item, c.lot) for c in cells if of(c).line == "stock"}
        self.jobs = {c.lot for c in cells if c.lot and (of(c).line == "work-in-progress" and of(c).element == "asset" or of(c).code == "held:job")}
        self.homes = {c: self.find(c) for c in cells}
        self.shelves = {}
        for c in cells:
            if self.homes[c] and money(c) and not of(c).contra:
                self.shelves.setdefault(self.homes[c], c)
        self.links, self.sends = {}, {}
        for start in close.chains:
            at_once = collections.defaultdict(list)
            for e in close.booked(start):
                at_once[e.effective].append(e)
            self.links.update({links[0].id: links for links in at_once.values()})
        self.leads = {link.id: links[0].id for links in self.links.values() for link in links}
        leads = [e for e in close.now.all if e.id in self.links and (self.touched(e) or e.id in watched)]
        self.turns = sorted(leads, key=lambda e: (e.effective, self.order(e), self.at[e.id]))

    def play(self):
        self.whole = Run(self, None, None).play(self.turns)

    def find(self, c):
        cls = of(c)
        if cls.element == "asset" and cls.line == "work-in-progress":
            return "work", "", "" if c.lot else c.place, c.lot
        if cls.code in ("held:job", "out:spent", *MAKES):
            return ("work", "", "", c.lot) if c.lot and c.lot in self.jobs else None
        if cls.line == "stock" or cls.element == "held" and good(c.unit) and cls.code not in ("held:service", "held:custody"):
            name = told(c)
            lot = c.lot if (name, c.lot) in self.own or cls.code in RIDES else ""
            return "shelf", name, "" if lot or self.close.wide else c.place, lot
        return None

    def linked(self, e):
        return self.links.get(e.id, [e])

    def leading(self, e):
        return self.close.book.by_id[self.leads.get(e.id, e.id)]

    def meets(self, e):
        pairs = [(self.homes[m.a], self.homes[m.b]) for link in self.linked(e) for m in link.moves]
        return {home for pair in pairs if pair[0] != pair[1] for home in pair if home is not None}

    def touched(self, e):
        return bool(self.meets(e))

    def order(self, e):
        if e.corrects:
            return 4
        turn = 3
        for row in self.rows(e, lambda e, i: True):
            a, b = self.homes[row.move.a], self.homes[row.move.b]
            if of(row.move.a).element == "in" and of(row.move.b).code == "held:service":
                return 0
            if a == b:
                continue
            if a is None and not work(b):
                return 0
            turn = 1 if work(b) else min(turn, 2) if work(a) else turn
        return turn

    def rows(self, lead, stands):
        links = self.linked(lead)
        if len(links) == 1:
            return [Row(self.at[lead.id], lead, i, m, m.amount) for i, m in enumerate(lead.moves) if stands(lead, i)]
        first, sums = {}, collections.Counter()
        for e in links:
            for i, m in enumerate(e.moves):
                if stands(e, i):
                    first.setdefault((m.a, m.b), (self.at[e.id], e, i, m))
                    sums[m.a, m.b] += m.amount
        rows = [Row(*first[ends], units - sums.get(ends[::-1], 0)) for ends, units in list(sums.items())]
        return sorted((row for row in rows if row.amount > 0), key=lambda row: (row.at, row.index))

    def came_with(self, lead, sent, stands):
        same = lambda x: any((x.a, x.b) == (row.move.a, row.move.b) for row in sent)
        mine = [(e, i) for e in self.linked(lead) for i, x in enumerate(e.moves) if same(x) and (e.id, i) in self.gifts]
        out = {}
        for e, i in mine:
            added(out, favors(self.gifts[e.id, i]) if stands(e, i) else {})
        return out if mine else None

    def brought(self, start, item):
        out, units = {}, 0
        for e in self.close.booked(start):
            for i, m in enumerate(e.moves):
                thing, some = goes(m)
                units -= some if thing == item else 0
                added(out, favors(self.gifts.get((e.id, i), {})) if thing == item and some < 0 else {})
        return out, units

    def steps(self, lead, row, stands):
        out = []
        for k, e in enumerate(self.linked(lead)):
            some = sum(m.amount if (m.a, m.b) == (row.move.a, row.move.b) else -m.amount if (m.b, m.a) == (row.move.a, row.move.b) else 0 for i, m in enumerate(e.moves) if stands(e, i))
            out += [(k, some)] if some else []
        return [(0, row.amount)] if any(units < 0 for _, units in out) or sum(units for _, units in out) != row.amount else out

    def keeper(self, e, m):
        return next((self.owners[lot] for lot in (m.a.lot, m.b.lot, e.at["lot"]) if self.owners.get(lot)), "")

    def named(self, e, m):
        return m.b.purpose or m.a.purpose or e.at["purpose"]

    def owner(self, e, m):
        return self.named(e, m) or self.keeper(e, m)


class Change:
    def __init__(self):
        self.cuts, self.drops, self.placed, self.fresh, self.sent, self.gifts = set(), set(), [], collections.defaultdict(list), collections.defaultdict(list), {}


class Run:
    def __init__(self, deck, homes, change):
        self.deck, self.homes, self.change, self.books = deck, homes, change or Change(), homes is not None and deck.whole
        self.pools, self.stood, self.legs, self.short = collections.defaultdict(Pool), {}, {}, 0
        self.rules, self.backs, self.came, self.loose, self.hauls = {}, {}, {}, False, collections.Counter()

    def play(self, turns):
        placed = collections.defaultdict(list)
        for spot, _, _, e in sorted(self.change.placed, key=lambda x: (*x[:3], self.deck.order(x[3]), self.deck.at[x[3].id])):
            placed[spot].append(e)
        for spot in range(len(turns) + 1):
            for e in placed[spot]:
                self.loose = True
                self.read(e)
                self.loose = False
            if spot < len(turns):
                self.read(turns[spot])
        return self

    def mine(self, home):
        return home is not None and (self.homes is None or home in self.homes)

    def stands(self, e, i):
        return (e.id, i) not in self.change.drops and (self.loose or (e.id, i) not in self.change.cuts)

    def read(self, lead):
        deck, outs, ins = self.deck, {}, []
        rows = deck.rows(lead, self.stands)
        for row in rows:
            a, b = deck.homes[row.move.a], deck.homes[row.move.b]
            if a != b and self.mine(a):
                outs.setdefault(a, []).append(row)
            elif a != b and self.mine(b):
                ins.append(row)
        gone = {home for home, own in outs.items() if any(self.goods(row) for row in own)}
        ins = [row for row in ins if of(row.move.a).code != "in:found" or deck.homes[row.move.b] not in gone]
        outs = sorted(outs.items(), key=lambda x: (work(x[0]), x[1][0].at, x[1][0].index))
        if lead.corrects:
            self.correct(lead, ins, outs)
            return
        pot = Pool() if any(crafts(row.move) for row in rows) else None
        for row in (row for row in ins if work(deck.homes[row.move.b])):
            self.arrive(lead, row)
        for home, own in outs:
            self.leave(lead, home, own, pot)
        for parting in self.change.sent.get(lead.id, ()):
            self.depart(lead, parting)
        rest = [row for row in ins if not work(deck.homes[row.move.b])]
        left = sum(row.amount for row in rest if crafts(row.move) and not blank(row.move.a))
        for row in rest:
            if crafts(row.move) and blank(row.move.a) and pot.fed:
                continue
            tags = {}
            if crafts(row.move) and not blank(row.move.a):
                tags = taken(pot.tags, row.amount, left)
                left -= row.amount
            self.arrive(lead, row, tags)
        for came in self.change.fresh.get(lead.id, ()):
            for start, item, units in came.backs:
                got, sources, parts, tags = self.give_back(start, item, units)
                if came.home:
                    self.hauls.update({(home, came.home): cost for home, cost in sources.items() if home != came.home and cost})
                    self.pools[came.home].add(got, parts, tags)
            if came.home:
                self.pools[came.home].add(came.units, {came.owner: came.cost} if came.cost else {}, came.tags)

    def goods(self, row):
        a, b = row.move.a, row.move.b
        return not money(a) and of(a).code not in MAKES and not blank(a) and of(b).element != "in"

    def correct(self, lead, ins, outs):
        came = {}
        for row in ins:
            units, booked, parts, tags = self.come(lead, row)
            had = came.setdefault(self.deck.homes[row.move.b], [0, 0, Pot(), {}])
            had[0], had[1] = had[0] + units, had[1] + booked
            for owner, part in parts.items():
                had[2].add(owner, part)
            added(had[3], tags)
        for home, own in outs:
            units, cargo = sum(row.amount for row in own if self.goods(row)), came.pop(home, None)
            if cargo and units > 0 and cargo[0] == units:
                self.pass_on(lead, home, own, *cargo)
                continue
            if cargo:
                self.pools[home].add(cargo[0], cargo[2].parts, cargo[3])
            self.leave(lead, home, own, None)
        for home, cargo in came.items():
            self.pools[home].add(cargo[0], cargo[2].parts, cargo[3])

    def give_back(self, start, item, units):
        mine = [(at, stood) for at, stood in self.stood.items() if at[0] == start and told(at[1]) == item]
        whole, got, parts, tags, sources = sum(stood["units"] for (_, c), stood in mine if not money(c)), 0, Pot(), {}, collections.Counter()
        for (_, c), stood in mine:
            leg, cost = self.legs[stood["row"][:3:2]], max(0, sum(stood["pot"].parts.values()))
            out = drawn(stood["pot"], cost if units >= whole else share(cost, units, whole))
            sources[stood["home"]] += sum(out.values())
            for owner, part in out.items():
                parts.add(owner, part)
            moved = {}
            if not money(c):
                some = stood["units"] if units >= whole else share(stood["units"], units, whole)
                moved = taken(stood["tags"], some, stood["units"])
                stood["units"], got = stood["units"] - some, got + some
                added(tags, moved)
            less = Pot()
            for owner, part in [*leg.parts.items(), *((owner, -part) for owner, part in out.items() if leg.parts)]:
                less.add(owner, part)
            rest = dict(leg.tags)
            added(rest, moved, -1)
            self.legs[stood["row"][:3:2]] = leg._replace(cost=leg.cost - sum(out.values()), parts=less.parts, tags=rest)
        return got, sources, parts.parts, tags

    def arrive(self, lead, row, more=()):
        units, _, parts, tags = self.come(lead, row)
        tags = dict(tags)
        added(tags, dict(more))
        self.enter(row, self.deck.homes[row.move.b], units, parts, tags)

    def come(self, lead, row):
        deck, m, key = self.deck, row.move, row[:3:2]
        a, amount = m.a, row.amount
        units, booked = 0 if money(a) or blank(a) else amount, amount if money(a) else 0
        stood = self.stood.get((deck.close.book.starts[lead.id], a))
        source, *told_before = self.books.came.get(key, (deck.homes[a], {}, {})) if self.books else (None,)
        if source is not None and source not in self.homes:
            return units, booked, *told_before
        there = max(0, sum(stood["pot"].parts.values())) if stood else 0
        if not self.books:
            self.backs[key] = there
        before = self.books.backs.get(key, 0) if self.books else there
        parts, tags = {}, {}
        if money(a):
            if not stood or there <= 0 and before <= 0:
                return units, booked, {deck.owner(row.entry, m): amount}, {}
            cost = max(0, amount + (there - before if amount >= before else signed(there - before, amount, before)))
            parts = drawn(stood["pot"], cost)
            self.legs[key] = Leg(row, amount, cost, parts if carried(a) else {}, {})
        elif of(a).element == "out":
            if stood and not blank(a):
                tags = taken(stood["tags"], amount, stood["units"])
                stood["units"] = max(0, stood["units"] - amount)
                self.legs[key] = Leg(row, 0, 0, {}, tags)
        else:
            owner = deck.owner(row.entry, m)
            if blank(a):
                added(tags, {("bare", told(a), owner): amount})
            for e in deck.linked(lead):
                for i, x in enumerate(e.moves):
                    if (x.a, x.b) == (m.a, m.b) and self.stands(e, i):
                        added(tags, favors(deck.gifts.get((e.id, i), {})))
            added(tags, self.change.gifts.get((row.entry.id, row.index), {}) if self.loose else {})
        if not self.books and stood:
            self.came[key] = stood["home"], dict(parts), dict(tags)
        return units, booked, parts, tags

    def enter(self, row, home, units, parts, tags):
        m, deck, whole = row.move, self.deck, work(home)
        turned = of(m.a).line == of(m.b).line == "stock" and m.a.item != m.b.item
        owner = deck.keeper(row.entry, m) if whole else deck.named(row.entry, m) if turned else ""
        self.pools[home].fed |= whole and any(mark == "bare" for mark, _, _ in tags)
        moved = {}
        for (mark, name, who), amount in tags.items():
            added(moved, {(mark, name, owner or who if mark == "bare" else who): amount})
        self.pools[home].add(units, {owner: sum(parts.values())} if owner else parts, moved)

    def sorted_out(self, rows):
        paid, fixed, goods, made, typed, sent = [], [], [], [], [], []
        for row in rows:
            a, b = row.move.a, row.move.b
            if money(a):
                ends = of(b).element in ("expense", "equity") or of(b).line in ("plant", "rights")
                (paid if ends or self.deck.homes[b] else fixed).append(row)
            elif of(a).code in MAKES:
                (typed if blank(a) else made).append(row)
            elif self.goods(row):
                goods.append(row)
            elif not blank(a):
                sent.append(row)
        over = [row for row in paid if of(row.move.b).code == "expense:other"] if sent else []
        return [row for row in paid if row not in over], fixed, goods, made, typed, sent, over

    def pass_on(self, lead, home, rows, units, booked, pot, tags):
        paid, fixed, goods, _, _, sent, _ = self.sorted_out(rows)
        cost, legs = max(0, sum(row.amount for row in paid) + sum(pot.parts.values()) - booked), []
        for row, part in zip(paid, split(cost, [row.amount for row in paid])):
            legs.append((row, row.amount, drawn(pot, part), {}, 0))
        for row in goods:
            legs.append((row, 0, {}, taken(tags, row.amount, units), row.amount))
            units -= row.amount
        self.pools[home].add(0, pot.parts, tags)
        self.fix(home, fixed, legs)
        for leg in legs:
            self.land(lead, *leg, None)
        if sent:
            self.legs[sent[0][:3:2]] = Leg(sent[0], 0, 0, {}, self.pools[home].send(home[1], amounts(sent), self.deck.came_with(lead, sent, self.stands)))

    def fix(self, home, fixed, legs):
        pool = self.pools[home]
        for row in fixed:
            own = self.deck.named(row.entry, row.move)
            first, parts = max(0, min(pool.pot.parts.get(own, 0), row.amount)), Pot()
            parts.add(own, first)
            pool.pot.add(own, -first)
            for owner, part in drawn(pool.pot, row.amount - first).items():
                parts.add(owner, part)
            legs.append((row, row.amount, parts.parts, {}, 0))

    def cost_now(self, lead, home, paid, every, made, rule, back):
        whole = work(home)
        if whole and not paid and not made:
            return 0, 0, 0, 0
        if not self.loose and not self.books:
            gone = 0 if back is None else min(back, every)
            return every - gone, every - gone, gone, gone
        known = self.books.rules.get((lead.id, home)) if self.books and not self.loose else None
        if known is None:
            return min(rule, paid) if whole else rule, paid, back or 0, 0
        before, booked, sent, gone = known
        return max(0, booked + (rule - before if not whole or booked >= before else signed(rule - before, booked, before))), booked, max(0, gone + (back or 0) - sent), gone

    def depart(self, lead, row):
        pool, units, known = self.pools[row.home], row.units - row.back, self.books.rules.get((lead.id, row.home)) if not self.loose else None
        plain, gone = pool.rule(row.back, row.price, units, 0)
        whole = max(0, plain + gone + known[1] - known[0] + known[3] - known[2]) if known else plain + gone
        gone = min(gone, whole) if units else whole
        drawn(pool.pot, gone, None if row.mixed else row.who)
        parts = drawn(pool.pot, whole - gone)
        self.short += max(0, row.back - pool.units)
        rest = pool.send(row.home[1], row.back, row.own)
        ready = min(units, pool.units)
        tags = taken(pool.tags, ready, pool.units)
        pool.units -= ready
        added(tags, {("bare", row.home[1], row.who): units - ready} if units > ready else {})
        self.short += units - ready
        keys = [Row(-1 - 3 * row.key - k, None, 0, None, 0) for k in range(3)]
        for key, leg in zip(keys, (Leg(keys[0], 0, gone, {}, rest), Leg(keys[1], 0, whole - gone, dict(parts), {}), Leg(keys[2], 0, 0, {}, dict(tags)))):
            self.legs[key[:3:2]] = leg
        for key, c, some, cost, own in ((keys[1], row.cells[0], 0, parts, {}), (keys[2], row.cells[1], units, {}, tags)):
            pot = Pot()
            for owner, part in cost.items():
                pot.add(owner, part)
            self.stood[row.start, c] = {"home": row.home, "row": key, "units": some, "pot": pot, "tags": dict(own)}

    def divided(self, lead, cost, whole, paid, goods):
        way = lambda row: self.deck.homes[row.move.b]
        booked, units = collections.Counter(), collections.Counter()
        for sums, rows in ((booked, paid), (units, goods)):
            for row in rows:
                sums[way(row)] += row.amount
        plain = split(cost, [row.amount for row in paid])
        if whole or len(booked) < 2 or set(booked) - set(units):
            return plain
        steps = [(way(row), some) for row, some in self.in_steps(lead, goods)]
        before, now = let_go(sum(row.amount for row in paid), steps), let_go(cost, steps)
        parts = {to: had + now[to] - before[to] for to, had in booked.items()}
        if min(parts.values()) < 0 or any(now[to] != before[to] for to in set(units) - set(parts)):
            return plain
        own = {to: iter(split(part, [row.amount for row in paid if way(row) == to])) for to, part in parts.items()}
        return [next(own[way(row)]) for row in paid]

    def in_steps(self, lead, goods):
        lasting = lambda row: self.deck.homes[row.move.b] is None
        steps = sorted(((lasting(row), k, row.at, row.index), row, some) for row in goods for k, some in ([(0, row.amount)] if lasting(row) else self.deck.steps(lead, row, self.stands)))
        return [(row, some) for _, row, some in steps]

    def leave(self, lead, home, rows, pot):
        paid, fixed, goods, made, typed, sent, over = self.sorted_out(rows)
        pool, whole, legs = self.pools[home], work(home), []
        units, back, price = amounts(goods), amounts(sent), self.deck.sends.get((lead.id, home), amounts(fixed) + amounts(over))
        rule, gone = (pool.cost(), 0) if whole else pool.rule(back, price, units, amounts(paid))
        every = amounts(paid) + (amounts(fixed) + amounts(over) if sent else 0)
        cost, booked, now, before = self.cost_now(lead, home, amounts(paid), every, made, rule, gone if sent else None)
        if not self.books:
            self.rules[lead.id, home] = rule, booked, gone, before
        if sent:
            gift = any(of(row.move.b).code in ("expense:aid", "equity:distributed") for row in paid)
            drawn(pool.pot, now, None if gift and units else self.deck.named(sent[0].entry, sent[0].move))
            self.short += max(0, back - pool.units)
            self.legs[sent[0][:3:2]] = Leg(sent[0], before, now, {}, pool.send(home[1], back, self.deck.came_with(lead, sent, self.stands)))
            left, less = max(0, before - amounts(over) - amounts(fixed)), []
            for row in paid:
                cut = min(left, row.amount) if of(row.move.b).code in ("expense:aid", "equity:distributed") else 0
                left -= cut
                less += [row._replace(amount=row.amount - cut)] if row.amount > cut else []
            paid = less
        for row, part in zip(paid, self.divided(lead, cost, whole, paid, goods)):
            legs.append((row, row.amount, drawn(pool.pot, part), {}, 0))
        rest = iter(split(0 if paid else cost, [row.amount for row in goods + made]))
        ready = min(units, pool.units)
        tags = taken(pool.tags, ready, pool.units)
        pool.units -= ready
        if units > ready and not whole:
            added(tags, {("bare", home[1], self.deck.owner(goods[0].entry, goods[0].move)): units - ready})
            self.short += units - ready
        marks, left = collections.defaultdict(dict), units
        for row, some in self.in_steps(lead, goods):
            added(marks[row[:3:2]], taken(tags, some, left))
            left -= some
        for row in goods:
            legs.append((row, 0, drawn(pool.pot, next(rest)), marks[row[:3:2]], row.amount))
        if made:
            tags, pool.tags, pool.units, left = pool.tags, {}, 0, sum(row.amount for row in made)
        for row in made:
            legs.append((row, 0, drawn(pool.pot, next(rest)), taken(tags, row.amount, left), row.amount))
            left -= row.amount
        for row in typed if made and not pool.fed else ():
            legs.append((row, 0, {}, {("bare", told(row.move.a), self.deck.owner(row.entry, row.move)): row.amount}, 0))
        if not sent:
            self.fix(home, fixed, legs)
        for leg in legs:
            self.land(lead, *leg, pot)

    def land(self, lead, row, booked, parts, tags, units, pot):
        m, key, deck = row.move, row[:3:2], self.deck
        home, leg = deck.homes[m.b], Leg(row, booked, sum(parts.values()), {}, {})
        if home is not None:
            if not self.books:
                self.came[key] = deck.homes[m.a], dict(parts), dict(tags)
            if self.mine(home):
                self.enter(row, home, units, parts, tags)
        elif pot is not None and of(m.b).code in POURS and not m.b.lot:
            pot.fed |= any(mark == "bare" for mark, _, _ in tags)
            added(pot.tags, tags)
        else:
            stood = self.stood.setdefault((deck.close.book.starts[lead.id], m.b), {"home": deck.homes[m.a], "row": row, "units": 0, "pot": Pot(), "tags": {}})
            stood["units"] += units
            for owner, part in parts.items():
                stood["pot"].add(owner, part)
            added(stood["tags"], tags)
            leg = leg._replace(parts=dict(parts) if carried(m.b) or is_open(m.b) or not money(m.b) else {}, tags=dict(tags))
        self.legs[key] = leg
