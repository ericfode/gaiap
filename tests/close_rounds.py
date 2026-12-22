"""The second close on all open entries at once: deals that come back are matched again, moments are tried, and the rounds of section 805 are played"""

import collections
import functools

from close_aims import Part
from close_deals import TIED
from close_origins import Touch, carried
from close_replay import Came, Change, Deck, Leg, Run, added, money, told
from close_reference import GONE, earning, ends, good, is_open, line_at, of, real, share, sort_key

NEAR = ("independent", "autonomous", "authority")
LINES = {"out:sold": "cost-of-sales", "out:used": "supplies", "out:lost": "casualties", "out:given": "aid-given"}
EVEN = True, 0, 0
AWAY, BORROWED = "held:away", "liability:borrowed"
Pair = collections.namedtuple("Pair", "by of units link price")
Fresh = collections.namedtuple("Fresh", "by units cost more backs")
World = collections.namedtuple("World", "kind cuts adds gone gains lows takes lines")
Way = collections.namedtuple("Way", "world spot late", defaults=(None, False))
Case = collections.namedtuple("Case", "kind entries lines wakes low high")


def lends(e):
    away, back = collections.Counter(), collections.Counter()
    for m in e.moves:
        for c, d in ends(m):
            away[c.unit] += d if of(c).code == AWAY else 0
            back[c.unit] -= d if of(c).code in GONE else 0
    return {unit: units for unit, units in away.items() if units > 0 and back[unit] > 0}


def parted(rows, amount):
    whole, upto, before = sum(rows.values()), 0, 0
    for c in sorted(rows, key=sort_key):
        upto += rows[c]
        reached = share(amount, upto, whole) if whole > 0 else 0
        yield c, reached - before
        before = reached


class Deal:
    def __init__(self, start, out, item, party):
        self.start, self.first, self.out, self.item, self.party = start, start, out, item, party
        self.place, self.plant, self.loose, self.units, self.paid, self.plain, self.blank = "", False, False, 0, 0, 0, 0
        self.takes, self.ends, self.cells, self.giver, self.pairs, self.seat, self.fixed = collections.Counter(), collections.Counter(), set(), None, [], None, False

    def pay(self, c, d, other):
        cls, beside = of(c), of(other)
        thing = cls.line in ("stock", "plant") and not cls.contra
        outside = beside.element in ("asset", "liability") and beside.line not in ("stock", "plant", "work-in-progress")
        if self.out:
            if cls.code in ("revenue:goods", "revenue:gain"):
                self.takes[c] -= d
            elif not (cls.line == "plant" and outside):
                return
            self.paid -= d
            return
        self.plain += d if thing and outside else 0
        self.cells |= {c} if thing and d > 0 else set()
        more = cls.code == "expense:other" or cls.code == "revenue:gain" and beside.element == "liability"
        self.ends[c] += d if more else 0
        self.paid += d if thing and outside or more else 0


class Returns:
    def __init__(self, close, starts):
        self.close, self.deals, self.late, self.links, takers = close, {}, set(), collections.defaultdict(list), {}
        now, begins = close.now, close.book.starts
        for link in (e for e in now.all if e.id in close.causes):
            own, away = begins[link.id], {c for m in link.moves for c in (m.a, m.b) if of(c).code == AWAY}
            for cause in close.causes[link.id] if away else ():
                if not lends(link):
                    self.late |= {cause, own}
                elif any(m.a in away for e in close.booked(cause) for m in e.moves):
                    self.late |= {takers[link.id], cause, own} if link.id in takers else set()
                    takers[link.id] = cause
                    self.links[cause].append((link, own))
                    self.links[own].append((link, cause))
        lent = {e.id for e in now.all if not e.corrects and any(of(m.b).code == AWAY and m.b.lot == e.id for m in e.moves)}
        self.late |= {begins[e.id] for e in now.all if e.touches(lambda c: of(c).code == AWAY and c.lot in lent)}
        lanes, ready, known = set(), list(starts), set()
        while ready:
            start = ready.pop()
            if start not in known:
                known.add(start)
                lanes |= {(deal.party, deal.item) for deal in self.read(start)}
                ready += [partner for _, partner in self.links[start]]
        if not lanes:
            return
        known |= {begins[e.id] for e in now.all if e.touches(lambda c: self.lane(c) in lanes)}
        for start in known | {partner for start in known for _, partner in self.links[start]}:
            self.deals[start] = self.read(start)
        self.marry()
        self.join()

    def lane(self, c):
        return (c.party, good(c.unit)[0]) if of(c).code in ("out:sold", "out:given", "in:bought", "in:given") and c.party and c.party != "unknown" and good(c.unit) else None

    def read(self, start):
        close, now = self.close, self.close.now
        own = [e for e in sorted(close.chains[start], key=lambda e: e.revision) if e.id not in close.causes]
        links, out, bare = [e for e in own if e.id in now.ids], {}, collections.Counter()
        loose, links = not links, links or [e for e in own if e in now.loose]
        sides = [(e, c, d, other) for e in links for m in e.moves for (c, d), other in zip(ends(m), (m.b, m.a))]
        for e, c, d, other in sides:
            code, left = of(c).code, of(c).code in ("out:sold", "out:given")
            away = bool(self.links[start]) and code == AWAY and of(other).code != AWAY
            if not good(c.unit) or not (left or away or code in ("in:bought", "in:given")):
                continue
            item, empty = good(c.unit)
            if empty:
                bare[item] -= 0 if left or away else d
                continue
            deal = out.setdefault((left, item), Deal(start, left, item, e.at["party"] if away else c.party))
            deal.units += d if left else -d
            deal.place = deal.place or other.place or c.place or e.at["place"]
            deal.plant |= of(other).code == "held:service"
            deal.cells |= {other} if of(other).element == "held" else set()
        gave = lambda c: of(c).element in ("equity", "revenue") and of(c).code != "revenue:gain"
        giver = next((m.a for e in links for m in e.moves if self.links[start] and of(m.b).code == BORROWED and gave(m.a)), None)
        for deal in out.values():
            deal.loose, deal.first, deal.giver, deal.blank = loose, links[0].id, None if deal.out else giver, bare[deal.item]
            for _, c, d, other in sides:
                if c.item == deal.item:
                    deal.pay(c, d, other)
        return [deal for deal in out.values() if deal.units > 0 and deal.party and deal.party != "unknown"]

    def marry(self):
        find = lambda start, item, out: next((deal for deal in self.deals.get(start, ()) if (deal.item, deal.out) == (item, out)), None)
        for cause in list(self.links):
            for link, own in self.links[cause]:
                if self.close.book.starts[link.id] == cause:
                    continue
                for unit, units in lends(link).items():
                    if good(unit) and not good(unit)[1]:
                        by, sale = find(cause, good(unit)[0], False), find(own, good(unit)[0], True)
                        if not by or not sale:
                            self.late |= {cause, own}
                            continue
                        price = self.worth(link, by.item)
                        by.paid += 0 if by.giver else price
                        by.pairs.append(Pair(by, sale, units, link, price))

    def worth(self, link, item):
        out = 0
        for m in link.moves:
            for (c, d), other in zip(ends(m), (m.b, m.a)):
                if c.item == item and (of(c).code in ("revenue:goods", "revenue:gain") or of(c).line == "plant" and of(other).line != "plant"):
                    out += d
        return out

    def join(self):
        self.every = [deal for deals in self.deals.values() for deal in deals]
        self.part = {(deal.party, deal.item): (deal.party, deal.item) for deal in self.every}
        for pair in (pair for deal in self.every for pair in deal.pairs):
            old, new = self.part[pair.by.party, pair.by.item], self.part[pair.of.party, pair.of.item]
            self.part = {lane: new if part == old else part for lane, part in self.part.items()}
        self.knots = {self.part_of(deal) for start in self.late for deal in self.deals.get(start, ())}

    def part_of(self, deal):
        return "lane", *self.part[deal.party, deal.item]

    def beside(self, start):
        return {self.part_of(deal) for deal in self.deals.get(start, ())}

    def tangled(self, start):
        return start in self.late or bool(self.beside(start) & self.knots if self.deals else False)

    def told(self, by):
        return sorted(((pair.of, pair.units) for pair in by.pairs), key=lambda x: self.close.book.by_id[x[0].start].key())

    def sit(self):
        for part in set(map(self.part_of, self.every)) if self.deals else ():
            used = collections.Counter()
            buys, sells = self.seated(part, lambda deal: deal.seat)
            for by in buys:
                by.fixed = self.draw(sells, used.copy(), by, by.units, lambda deal: deal.seat) != self.told(by)
                used.update(dict(self.told(by)))

    def seated(self, part, seat):
        mine = sorted((deal for deal in self.every if self.part_of(deal) == part and seat(deal)), key=lambda deal: seat(deal)[0])
        return [deal for deal in mine if not deal.out], [deal for deal in mine if deal.out]

    def draw(self, sells, used, by, units, seat):
        found, spot = [], seat(by)
        if units <= 0 or by.blank > 0 or by.giver:
            return found
        near = self.close.kind_of(by.party) in NEAR
        for sale in (sale for sale in sells if (sale.party, sale.item) == (by.party, by.item)):
            then = seat(sale)
            if then[0] >= spot[0]:
                break
            if not (by.loose or sale.loose or then[1] < spot[1]) or spot[1] - then[1] > self.close.idle or near and sale.place != by.place or sale.plant != by.plant:
                continue
            some = min(units, sale.units - used[sale])
            if some > 0:
                used[sale] += some
                units -= some
                found.append((sale, some))
        return sorted(found, key=lambda x: self.close.book.by_id[x[0].start].key())

    def turn(self, moved):
        lost, terms, stays = [], [], []
        seat = lambda deal: moved[deal] if deal in moved else deal.seat
        for part in sorted(set(map(self.part_of, moved))):
            buys, sells = self.seated(part, seat)
            used, held = collections.Counter(), {}
            for by in (by for by in buys if by.fixed):
                held[by] = [(sale, units) for sale, units in self.told(by) if seat(sale)]
                used.update(dict(held[by]))
            for by in buys:
                own, booked = held.get(by, []), self.told(by)
                rest = sum(units for _, units in booked) - sum(units for _, units in own) if by.fixed else by.units
                sums = collections.Counter(dict(own))
                sums.update(dict(self.draw(sells, used, by, rest, seat)))
                found = sorted(sums.items(), key=lambda x: self.close.book.by_id[x[0].start].key())
                if found == booked:
                    stays.append(by)
                else:
                    terms.append((by, found))
            lost += [pair for by in self.every if self.part_of(by) == part and by not in stays for pair in by.pairs]
        done = collections.defaultdict(lambda: [0, 0])
        for pair in (pair for by in stays for pair in by.pairs):
            done[pair.of] = [done[pair.of][0] + pair.units, done[pair.of][1] + pair.price]
        return lost, [self.renewed(by, found, done) for by, found in sorted(terms, key=lambda x: seat(x[0])[0])]

    def renewed(self, by, found, done):
        backs = []
        for sale, units in found:
            price = share(sale.paid - done[sale][1], units, sale.units - done[sale][0])
            done[sale] = [done[sale][0] + units, done[sale][1] + price]
            backs.append((sale, units, price))
        back = sum(units for _, units, _ in backs)
        paid = share(by.paid, back, by.units)
        return Fresh(by, by.units - back, by.paid - paid, 0 if by.giver else paid - sum(price for *_, price in backs), backs)


def stirs(world):
    return {*world.gains, *(v for v, low in world.lows.items() if low != (0, 0))}


class Follow:
    def __init__(self):
        self.gains, self.lost, self.sold, self.blind, self.bare, self.things, self.cases = *(collections.Counter() for _ in range(6)), []

    def verdicts(self):
        return {v for sums in (self.gains, self.lost, self.sold) for v, amount in sums.items() if amount} | {v for sums in (self.blind, self.bare) for (v, _), units in sums.items() if units} | {v for world in self.cases for v in stirs(world)}


class Group:
    def __init__(self, rounds, homes, starts):
        deck, self.homes, self.starts = rounds.deck, homes, starts
        self.turns = [e for e in deck.turns if deck.meets(e) & homes or rounds.returns.beside(e.id) & homes]
        self.spots, self.crowd = {e.id: i for i, e in enumerate(self.turns)}, {}
        run = Run(deck, homes, None).play(self.turns)
        self.legs, self.short = run.legs, run.short
        assert all(deck.whole.legs[key][1:] == leg[1:] for key, leg in self.legs.items())


class Rounds:
    def __init__(self, close):
        self.close, now, self.book = close, close.now, close.book
        self.starts = sorted(close.doubted(), key=lambda start: self.book.by_id[start].key())
        self.worlds = {start: list(close.worlds(start)) for start in self.starts}
        self.returns, self.groups, self.group, self.left = Returns(close, self.starts), [], {}, {}
        self.ways = {start: [Way(world) for world in worlds] for start, worlds in self.worlds.items()}
        self.seen = {start: next((now.end if e.time is None else min(now.end, e.time) for world in worlds for e in world.adds), 0) for start, worlds in self.worlds.items()}
        self.own = {start: {v for world in worlds for e in world.adds for name in self.names(e) for v in close.orders(name)} for start, worlds in self.worlds.items()}
        self.begins = {v.name: close.began(v.subject) for v in close.board.values() if v.span == "start"}
        if self.starts:
            self.deck = Deck(close, set(self.returns.deals))
            self.gather()
            self.returns.sit()
            for start in self.starts:
                self.ways[start] = self.possible(start)

    def names(self, e):
        return {name for name in (e.at["purpose"], *(c.purpose for m in e.moves for c in (m.a, m.b))) if name}

    def touched(self, start):
        keys = [(self.book.by_id[name], i) for world in self.worlds[start] for name, i in world.cuts] + [(e, i) for world in self.worlds[start] for e in world.adds for i in range(len(e.moves))]
        pairs = [(self.deck.homes[e.moves[i].a], self.deck.homes[e.moves[i].b]) for e, i in keys]
        return {home for a, b in pairs if a != b for home in (a, b) if home is not None} | self.returns.beside(start)

    def roads(self):
        out, stood = collections.defaultdict(set), {}
        extra = sorted({e for worlds in self.worlds.values() for world in worlds for e in world.adds}, key=lambda e: e.key())
        for lead in [*self.deck.turns, *extra]:
            fed, made, start = [], [], self.book.starts[lead.id]
            for m in (m for e in self.deck.linked(lead) for m in e.moves):
                a, b = self.deck.homes[m.a], self.deck.homes[m.b]
                if a == b:
                    continue
                back = stood.get((start, m.a)) if a is None and lead.corrects else a
                if b is None:
                    stood[start, m.b] = a
                    fed += [a] if of(m.b).code in ("out:used", "out:spent") and not m.b.lot else []
                elif back is not None:
                    out[back].add(b)
                elif of(m.a).code in ("in:made", "in:mined", "in:salvaged", "in:looted") and not m.a.lot:
                    made.append(b)
            for a in fed:
                for b in made:
                    out[a].add(b)
                    out[b].add(a)
        return out

    def gather(self):
        roads, sets = self.roads(), []
        touched = {start: self.touched(start) for start in self.starts}
        joined = [homes for homes in touched.values() if homes]
        reached = set().union(*joined)
        for deal in self.returns.every if self.returns.deals else ():
            if self.returns.part_of(deal) in reached:
                joined.append({self.returns.part_of(deal), *(self.deck.homes[c] for c in deal.cells if self.deck.homes[c])})
        ready = list(set().union(*joined))
        known = set(ready)
        while ready:
            home = ready.pop()
            joined.append({home, *roads[home]})
            ready += roads[home] - known
            known |= roads[home]
        for homes in joined:
            homes, rest = set(homes), []
            for other in sets:
                if other & homes:
                    homes |= other
                else:
                    rest.append(other)
            sets = [*rest, homes]
        for homes in sets:
            mine = [start for start in self.starts if touched[start] & homes]
            if mine:
                group = Group(self, homes, [start for start in mine if not self.returns.tangled(start)])
                self.groups.append(group)
                bases = {start: self.moments(group, start, touched[start], mine) for start in group.starts}
                for start in mine:
                    if self.returns.tangled(start):
                        self.left[start] = self.wide(group, mine)
                    else:
                        self.group[start] = group
                        beside = {spot for other in group.starts if other != start and touched[other] & touched[start] for spot in bases[other]}
                        self.ways[start] = [way for world in self.worlds[start] for way in self.stands(world, bases[start], beside, self.seen[start], group)]
                for start in group.starts:
                    group.crowd.update({(spot, start): Way(next(world for world in self.worlds[start] if world.adds), spot) for spot in bases[start]})
        for group in self.groups:
            for e in group.turns:
                for deal in self.returns.deals.get(e.id, ()):
                    deal.seat = 4 * group.spots[e.id] + 2, e.effective

    def wide(self, group, starts):
        out, board = {"earned", "repeats", "without-friends", "solvent"}, self.close.board
        for e in [link for lead in group.turns for link in self.deck.linked(lead)] + [e for start in starts for world in self.worlds[start] for e in world.adds]:
            for c in (c for m in e.moves for c in (m.a, m.b)):
                purpose = c.purpose or e.at["purpose"]
                out |= {*self.close.paying(purpose, c.place or e.at["place"]), *self.close.orders(purpose)}
        return {v for v in out if v in board}

    def moments(self, group, start, touched, mine):
        now, seen, adds = self.close.now, self.seen[start], next((world.adds for world in self.worlds[start] if world.adds), None)
        if not adds:
            return set()
        upto, before = lambda limit: sum(1 for e in group.turns if e.effective <= limit), lambda limit: sum(1 for e in group.turns if e.effective < limit)
        names = {name for e in [*group.turns, *(e for other in mine for world in self.worlds[other] for e in world.adds)] for name in self.names(e)}
        orders = {v for name in names for v in self.close.orders(name)}
        last = upto(seen)
        spots = {min(before(self.begins[v]), last) for v in orders if self.begins[v] is not None and self.begins[v] <= seen}
        spots.add(min(upto(now.start), last) if seen > now.start else last)
        if adds[0].effective is not None:
            return {last}
        near = lambda e: self.returns.beside(e.id) & touched or self.deck.meets(e) & touched
        return spots | {k + 1 for k in range(min(spots), last) if near(group.turns[k])}

    def stands(self, world, bases, beside, seen, group):
        if not world.adds:
            return [Way(world)]
        last = sum(1 for e in group.turns if e.effective <= seen)
        late = {spot for spot in beside if min(bases) <= spot <= last} if world.adds[0].effective is None else ()
        return [Way(world, spot, after) for spot, after in sorted({(spot, False) for spot in bases} | {(spot, True) for spot in late})]

    def possible(self, start):
        ways, group, fits, alone = self.ways[start], self.group.get(start), [], True
        short = lambda turned: self.run(group, turned)[0].short
        for way in ways:
            if way.spot is not None and not way.late:
                alone = short([(start, way)]) <= group.short
            beside = [(other, then) for (spot, other), then in group.crowd.items() if spot == way.spot and other != start] if way.late and alone else []
            if way.spot is None or alone and (not way.late or short([*beside, (start, way)]) <= short([*beside, (start, way._replace(late=False))])):
                fits.append(way)
        return fits if any(way.spot is not None for way in fits) else ways

    def change(self, group, turned):
        out, moved = Change(), {}
        for start, (world, spot, late) in turned:
            out.cuts |= world.cuts
            out.placed += [(spot, late, e) for e in world.adds] if spot is not None else []
            for deal in self.returns.deals.get(start, ()):
                if world.gone:
                    moved[deal] = None
                if spot is not None and deal.loose:
                    first = self.close.now.start
                    moved[deal] = 4 * spot + late, first if spot == 0 else max(group.turns[spot - 1].effective, min(first, self.seen[start]))
        lost, fresh = self.returns.turn(moved) if moved else ([], [])
        out.cuts |= {(pair.link.id, i) for pair in lost for i in range(len(pair.link.moves))}
        for row in fresh:
            deal, e = row.by, self.book.by_id[row.by.start]
            for link in self.close.chains[deal.start]:
                out.drops |= {(link.id, i) for i, m in enumerate(link.moves) if deal.item in (told(m.a), told(m.b))}
            tags = {("bare", deal.item, e.at["purpose"]): row.units} if deal.giver and row.units > 0 else {}
            backs = [(sale.start, deal.item, units) for sale, units, _ in row.backs]
            out.fresh[deal.first if deal.loose else deal.start].append(Came(self.home_of(deal), row.units, row.cost, e.at["purpose"], tags, backs))
        return out, lost, fresh

    def home_of(self, deal):
        return next((self.deck.homes[c] for c in sorted(deal.cells, key=sort_key) if self.deck.homes[c]), None)

    def run(self, group, turned):
        change, lost, fresh = self.change(group, turned)
        return Run(self.deck, group.homes, change).play(group.turns), change, lost, fresh

    @functools.lru_cache(None)
    def follow(self, group, key):
        out, turned = Follow(), [(start, self.ways[start][way - 1]) for start, way in zip(group.starts, key) if way]
        if not turned:
            return out
        run, change, lost, fresh = self.run(group, turned)
        gone, placed = {start for start, (world, *_) in turned if world.gone}, {e.id for *_, e in change.placed}
        for key in sorted({*run.legs, *group.legs}):
            was, leg = group.legs.get(key), run.legs.get(key)
            name = self.deck.entries[key[0]].id
            if leg is None and self.book.starts[name] in gone:
                continue
            self.read(out, was if name not in placed else None, leg or Leg(was.row))
        for start, (world, *_) in turned:
            for name, i in () if world.gone else world.cuts:
                e = self.book.by_id[name]
                self.reach(out.gains, [touch for touch in self.close.touches(e, {i}) if touch.owner is not None], 1)
        for row in fresh:
            self.trade(out, row)
        loose = collections.defaultdict(set)
        for pair in lost:
            loose[pair.of.start].add(pair.link.id)
        out.cases = [self.close.freed(start, links) for start, links in loose.items() if start not in gone]
        return out

    def reach(self, sums, posts, sign):
        for v, amount in self.close.effects(posts, sign)[0].items():
            sums[v] += amount

    def spot(self, e, end=None):
        during = e in self.close.now.loose or e.effective > self.close.now.start
        return during, self.close.friendly(e), end and end.purpose or e.at["purpose"], end and end.place or e.at["place"]

    def named(self, spot, whole=True):
        during, _, purpose, place = spot
        found = self.close.orders(purpose) if not during else self.close.named(purpose, place) if whole else self.close.paying(purpose, place)
        return [v for v in found if v in self.close.board]

    def shift(self, out, spot, c, delta):
        self.reach(out.gains, [Touch(c, delta, *spot[:2])], 1)
        if of(c).element == "asset":
            out.things[self.close.thing_of(c)] -= delta

    def store(self, out, spot, shelf, delta):
        if shelf is None:
            out.gains["solvent"] += delta
        else:
            self.shift(out, spot, shelf, delta)

    def charged(self, spot, line):
        return [v for v in self.named(spot) if not (v == "without-friends" and spot[1] or v == "repeats" and not self.close.now.repeats(line_at(line)))]

    def read(self, out, was, leg):
        m, homes, cost = leg.row.move, self.deck.homes, leg.cost - leg.booked
        end, sign = (m.b, 1) if homes[m.b] is None else (m.a, -1)
        spot, code = self.spot(leg.row.entry, end), of(end).code
        for c, delta in ((m.a, -cost), (m.b, cost)) if money(m.a) and cost else ():
            self.shift(out, spot, c, delta)
        if homes[end] is not None:
            return
        missing = code == "out:missing"
        given = code == "out:given" and self.close.kind_of(end.party) in TIED
        if not money(m.a) and cost:
            self.store(out, spot, self.deck.shelves.get(homes[m.a if sign > 0 else m.b]), -sign * cost)
            for v in self.charged(spot, LINES[code]) if code in LINES and not given else ():
                out.gains[v] -= sign * cost
        if missing and not money(m.a) or money(m.a) and is_open(end):
            for v in self.named(spot):
                out.lost[v] += sign * cost
        parts, tags = dict(leg.parts), dict(leg.tags)
        added(parts, was.parts if was else {}, -1)
        added(tags, was.tags if was else {}, -1)
        if is_open(end) or missing or carried(end) or code == "out:lost" and not spot[2]:
            for owner, part in parts.items():
                for v in self.owned(spot, spot[2] if is_open(end) or missing else "", owner):
                    if is_open(end) or missing:
                        out.lost[v] += sign * part
                    else:
                        out.gains[v] -= sign * part
        for (mark, name, who), units in tags.items() if code in GONE else ():
            if mark == "bare" and not given:
                for v in self.named(spot):
                    out.bare[v, name] += sign * units
                for v in self.owned(spot, spot[2], who) if code in ("out:lost", "out:missing") else ():
                    out.bare[v, name] += sign * units
            elif mark != "bare" and not missing:
                apart = ["without-friends"] if spot[0] and not spot[1] else []
                if mark == "blind":
                    for v in self.named(spot, False) + apart:
                        out.blind[v, name] += sign * units
                    continue
                for v in self.named(spot, False):
                    out.lost[v] += sign * units
                for v in apart:
                    out.gains[v] -= sign * units

    def owned(self, spot, named, who):
        above = self.close.up("purpose", named) if named else ()
        names = [name for name in (self.close.up("purpose", who) if who else ()) if name and name not in above and (spot[0] or self.close.lives(name))]
        return [f"pays:purpose:{name}" for name in names if f"pays:purpose:{name}" in self.close.board]

    def trade(self, out, row):
        deal, close = row.by, self.close
        start = self.book.by_id[deal.start]
        spot, home = self.spot(start), self.home_of(deal)
        shelf = next((c for c in sorted(deal.cells, key=sort_key) if money(c)), self.deck.shelves.get(home))
        moves = [m for e in close.chains[deal.start] for m in e.moves]
        for pair in deal.pairs:
            debt = None
            for m in moves:
                if of(m.a).element == "asset" and m.b == shelf and m.a.lot == pair.of.start:
                    self.shift(out, spot, m.a, m.amount)
                    self.shift(out, spot, m.b, -m.amount)
                debt = m.b if of(m.b).code == BORROWED and m.b.lot == pair.of.start else debt
            if debt:
                self.shift(out, spot, debt, -pair.price)
                if deal.giver:
                    self.shift(out, spot, deal.giver, pair.price)
        self.store(out, spot, shelf, row.cost - deal.plain)
        waived = max(0, -row.more)
        for c, amount in deal.ends.items():
            self.shift(out, spot, c, -amount)
            waived += min(amount, 0)
        for v in self.named(spot, False) if close.kind_of(deal.party) not in NEAR else ():
            out.lost[v] += waived
        for v in self.charged(spot, "other-costs" if row.more > 0 else "disposal-gains") if row.more else ():
            out.gains[v] -= row.more
        for sale, _, price in row.backs:
            then = self.spot(self.book.by_id[sale.start])
            for c, amount in parted(sale.takes, price):
                self.shift(out, then, c, amount)
                for name in close.up("purpose", c.purpose) if of(c).code == "revenue:goods" else ():
                    if f"pays:purpose:{name}" in close.board and (then[0] or close.lives(name)):
                        out.sold[f"pays:purpose:{name}"] -= amount

    def lead(self, start, way):
        return way if way and (self.ways[start][way - 1].spot is not None or self.ways[start][way - 1].world.cuts) else 0

    def allows(self, start, way, v):
        world, spot, _ = self.ways[start][way - 1]
        if not world.adds or v in self.own[start]:
            return True
        seen, group, begins = self.seen[start], self.group.get(start), self.close.now.start
        times = [e.effective for e in group.turns] if group else []
        if v in self.begins:
            since = self.begins[v]
            return since is not None and seen >= since and (spot is None or spot >= sum(1 for time in times if time < since))
        if seen > begins:
            return spot is None or spot >= sum(1 for time in times if time <= begins)
        return self.close.board[v].span == "end" and (spot is None or spot == sum(1 for time in times if time <= seen))

    @functools.lru_cache(None)
    def in_world(self, start, way, v, side):
        world = self.ways[start][way - 1][0]
        if side == "high":
            return *world.gains.get(v, (0, 0)), {}, {}
        return *(world.lows.get(v, (0, 0)) or (0, 0)), world.takes(v), {}

    @functools.lru_cache(None)
    def in_follow(self, group, key, v, side):
        follow = self.follow(group, key)
        amount, sold, takes, bags = follow.gains[v], follow.sold[v], collections.Counter(), collections.Counter()
        for world in follow.cases:
            more, price = world.gains.get(v, (0, 0)) if side == "high" else world.lows.get(v, (0, 0)) or (0, 0)
            amount, sold = amount + more, sold + price
            takes.update(world.takes(v) if side == "low" else {})
        if side == "low":
            amount -= follow.lost[v]
            bags = {(mark, name): units for mark, rows in (("blind", follow.blind), ("bare", follow.bare)) for (at, name), units in rows.items() if at == v and units}
            if not self.close.pays(v):
                takes.update({thing: units for thing, units in follow.things.items() if v != "pays-debts" or thing[0] == "cash"})
        return amount, sold, takes, bags

    def tally(self, v, side, hand):
        amount, sold, takes, bags, keys = 0, 0, collections.Counter(), collections.Counter(), collections.defaultdict(dict)
        parts = [self.in_world(start, way, v, side) for start, way in hand.items() if way]
        for start, way in hand.items():
            if start in self.group:
                keys[self.group[start]][start] = self.lead(start, way)
        parts += [self.in_follow(group, tuple(own.get(start, 0) for start in group.starts), v, side) for group, own in keys.items()]
        for more, price, taken, bag in parts:
            amount, sold = amount + more, sold + price
            takes.update(taken)
            bags.update(bag)
        for (mark, name), units in bags.items():
            if mark == "blind" and units > 0:
                amount = None
            if mark == "bare" and amount is not None:
                before = self.close.ladder.taken[v, name]
                steps = [0 if units <= 0 else self.close.dearest(name, units) for units in (before + units, before)]
                amount = None if None in steps else amount - steps[0] + steps[1]
        return amount, sold, takes

    def answer(self, v, side, hand, others):
        amount, sold, takes = self.tally(v, side, hand)
        if side == "high":
            return True, -amount, -sold
        if amount is None:
            return False, 0, 0
        spare = sum(self.close.spared(v, thing, undone, others.get(thing, 0)) - self.close.spared(v, thing, 0, others.get(thing, 0)) for thing, undone in takes.items())
        return True, amount + spare, sold

    def begin(self, start, none, v):
        ways = self.ways[start]
        if none:
            return next((i + 1 for i, (world, *_) in enumerate(ways) if not world.adds), 0)
        return next((i + 1 for i, (world, *_) in enumerate(ways) if world.adds and self.allows(start, i + 1, v)), 0)

    def worst(self, v, side, starts, others):
        met = EVEN
        for none in (False, True):
            hand = {start: self.begin(start, none, v) for start in starts}
            now = self.answer(v, side, hand, others)
            while True:
                met, turned = min(met, now), dict(hand)
                for start in starts:
                    best = now, hand[start]
                    for way in range(len(self.ways[start]) + 1):
                        if way != hand[start] and (not way or self.allows(start, way, v)):
                            found = self.answer(v, side, {**hand, start: way}, others)
                            best = (found, way) if found < best[0] else best
                    met, turned[start] = min(met, best[0]), best[1]
                hand = turned
                after = self.answer(v, side, hand, others)
                if after >= now:
                    break
                now = after
        return met

    def alone(self, start, way):
        group = self.group.get(start)
        return (group, tuple(self.lead(start, way) if other == start else 0 for other in group.starts)) if group and self.lead(start, way) else None

    def together(self, v, others, aside):
        touched = [start for start in self.starts if start not in (aside if v == "without-friends" else ()) and
                   (any(v in stirs(world) for world in self.worlds[start]) or start in self.group and v in self.stirred(self.group[start]))]
        if not touched:
            return None
        lost = any(v in wide for wide in self.left.values())
        endless = lost or any(world.lows.get(v, 0) is None for start in touched for world in self.worlds[start])
        low = EVEN if endless else self.worst(v, "low", touched, others)
        high = EVEN if lost else self.worst(v, "high", touched, others)
        return touched, low[1] if low[0] else None, -high[1], max(0, -low[2]), max(0, -high[2])

    @functools.lru_cache(None)
    def stirred(self, group):
        keys = [self.alone(start, way + 1)[1] for start in group.starts for way in range(len(self.ways[start])) if self.alone(start, way + 1)]
        first = lambda start, none: next((i + 1 for i, (world, *_) in enumerate(self.ways[start]) if bool(world.adds) != none), 0)
        keys += [tuple(self.lead(start, first(start, none)) for start in group.starts) for none in (False, True)]
        return set().union(*(self.follow(group, key).verdicts() for key in keys))

    def found(self, start, v):
        low, high = (EVEN, None), (EVEN, None)
        for k, (world, *_) in enumerate(self.ways[start]):
            if not self.allows(start, k + 1, v):
                continue
            up, more, _ = self.tally(v, "high", {start: k + 1})
            high = ((True, up, more), k) if (True, up, more) > high[0] else high
            if world.lows.get(v, 0) is not None:
                down, price, _ = self.tally(v, "low", {start: k + 1})
                worst = (False, 0, 0) if down is None else (True, down, price)
                low = (worst, k) if worst < low[0] else low
        return low, high
