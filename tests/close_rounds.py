"""The second close on all open entries at once: deals that come back are matched again, moments are tried, and the rounds of section 805 are played"""

import collections
import functools

from close_aims import Part
from close_deals import CAME, NEAR, TIED, sent_in, signed
from close_origins import Touch, carried
from close_replay import Came, Change, Deck, Leg, Parting, Run, added, blank, money, told
from close_reference import GONE, earning, ends, good, is_open, line_at, of, real, share, sort_key

LINES = {"out:sold": "cost-of-sales", "out:used": "supplies", "out:lost": "casualties", "out:given": "aid-given"}
EVEN = True, 0, 0
AWAY, BORROWED = "held:away", "liability:borrowed"
AWAY_FOR_GOOD = ("out:sold", "out:given")
Pair = collections.namedtuple("Pair", "by of units link price")
Back = collections.namedtuple("Back", "of units price")
Fresh = collections.namedtuple("Fresh", "by units cost more backs")
Sent = collections.namedtuple("Sent", "by units price paid backs")
World = collections.namedtuple("World", "kind cuts adds gone gains lows takes lines guests")
Face = collections.namedtuple("Face", "friendly party result")
Rest = collections.namedtuple("Rest", "stays owes", defaults=(0, 0))
Way = collections.namedtuple("Way", "world spot late time", defaults=(None, False, 0))
Case = collections.namedtuple("Case", "kind entries lines wakes low high")
Anew = collections.namedtuple("Anew", "time party place purpose terms", defaults=("", "", "", {}))


def opens(e):
    return e.touches(lambda c: of(c).code in ("equity:opening", "in:opening"))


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


def gave(c):
    return of(c).element in ("equity", "revenue") and of(c).code != "revenue:gain"


def borrows(e):
    owed = lambda c: of(c).code == BORROWED and not c.lot
    return any(owed(m.a) and gave(m.b) or owed(m.b) and gave(m.a) for m in e.moves)


def arrived(entries):
    out = collections.Counter()
    for c, d in (end for e in entries for m in e.moves for end in ends(m)):
        if of(c).code in CAME and good(c.unit) and not good(c.unit)[1]:
            out[good(c.unit)[0]] -= d
    return out


def sums(backs):
    backs = list(backs)
    return sum(back.units for back in backs), sum(back.price for back in backs)


def matched(backs):
    return [(back.of, back.units) for back in backs]


class Deal:
    def __init__(self, start, out, item, party):
        self.start, self.first, self.out, self.item, self.party = start, start, out, item, party
        self.place, self.lot, self.plant, self.loose, self.gift, self.swap = "", "", False, False, False, False
        self.units, self.paid, self.plain, self.blank, self.sent, self.sends = 0, 0, 0, 0, 0, (0, 0)
        self.takes, self.ends, self.cells, self.giver, self.pairs, self.seat, self.fixed = collections.Counter(), collections.Counter(), set(), None, [], None, False
        self.lane = party, item, ""

    def pay(self, c, d, other):
        cls, beside = of(c), of(other)
        thing = cls.line in ("stock", "plant") and not cls.contra
        outside = beside.element in ("asset", "liability") and beside.line not in ("stock", "plant", "work-in-progress")
        if self.out:
            self.gift |= cls.code in ("expense:aid", "equity:distributed")
            self.swap |= thing and cls.line == beside.line == "plant" and not beside.contra and c.lot != other.lot
            if cls.code == ("revenue:gain" if self.plant else "revenue:goods"):
                self.takes[c] -= d
            self.paid -= d if cls.code == "revenue:gain" or cls.code == "revenue:goods" and not self.plant or thing and outside else 0
            return
        self.plain += d if thing and outside else 0
        self.cells |= {c} if thing and d > 0 else set()
        more = cls.code == "expense:other" or cls.code == "revenue:gain" and beside.element == "liability"
        self.ends[c] += d if more else 0
        self.paid += d if thing and outside or more else 0


class Shelf:
    def __init__(self):
        self.left = {}

    def put(self, deal, units, paid):
        if units > 0 and (deal.out or paid > 0 and deal.blank <= 0):
            self.left[deal] = units, paid

    def take(self, backs):
        for of, units, price in backs:
            if of in self.left:
                self.left[of] = self.left[of][0] - units, self.left[of][1] - price


class Returns:
    def __init__(self, close, starts, look=None):
        self.close, self.deals, self.every, self.knots, self.late, self.links, takers = close, {}, [], set(), set(), collections.defaultdict(list), {}
        self.now, self.undone, begins = look or close.now, [], close.book.starts
        now = self.now
        for link in (e for e in now.all if e.id in close.causes):
            own, away = begins[link.id], {c for m in link.moves for c in (m.a, m.b) if of(c).code == AWAY}
            self.late |= {own, *close.causes[link.id]} if borrows(link) else set()
            for cause in close.causes[link.id] if away else ():
                if not lends(link):
                    self.late |= {cause, own}
                elif any(m.a in away for e in close.chains[cause] if e.id in now.ids for m in e.moves):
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
        if not starts:
            return
        lanes |= {self.lane(m.b) for e in now.all for m in e.moves if of(m.a).element == "held" and of(m.b).code in CAME} - {None}
        if not lanes:
            return
        known |= {begins[e.id] for e in now.all if e.touches(lambda c: self.lane(c) in lanes)}
        known |= {partner for start in known for _, partner in self.links[start]}
        for start in sorted(known, key=lambda start: close.book.by_id[start].key()):
            self.deals[start] = self.read(start)
        self.every = [deal for deals in self.deals.values() for deal in deals]
        self.rank = {deal: i for i, deal in enumerate(self.every)}
        self.marry()
        self.join()
        self.settle()

    def lane(self, c):
        return (c.party, good(c.unit)[0]) if of(c).code in (*AWAY_FOR_GOOD, *CAME) and c.party and c.party != "unknown" and good(c.unit) else None

    def read(self, start):
        close, now = self.close, self.now
        chain = sorted(close.chains[start], key=lambda e: e.revision)
        own = [e for e in chain if e.id not in close.causes]
        links, out, bare = [e for e in own if e.id in now.ids], {}, collections.Counter()
        loose, links = not links, links or [e for e in own if e in now.loose]
        sides = [(e, c, d, other) for e in links for m in e.moves for (c, d), other in zip(ends(m), (m.b, m.a))]
        came, booked = arrived(links), arrived(e for e in chain if e.id in now.ids)
        for e, c, d, other in sides:
            code, away = of(c).code, bool(self.links[start]) and of(c).code == AWAY and of(other).code != AWAY
            if not good(c.unit) or not (away or code in (*AWAY_FOR_GOOD, *CAME)):
                continue
            item, empty = good(c.unit)
            left = code in AWAY_FOR_GOOD or not away and came[item] < 0
            if empty:
                bare[item] -= 0 if left or away else d
                continue
            deal = out.setdefault((left, item), Deal(start, left, item, e.at["party"] if away else c.party))
            deal.units += d if left else -d
            deal.place = deal.place or close.port(e, other.place, c.place)
            deal.gift |= code == ("out:given" if left else "in:given")
            if of(other).code == "held:service":
                deal.plant, deal.lot = True, other.lot
            deal.cells |= {other} if of(other).element == "held" else set()
        giver = next((m.a for e in links for m in e.moves if self.links[start] and of(m.b).code == BORROWED and gave(m.a)), None)
        for deal in out.values():
            deal.loose, deal.first, deal.giver, deal.blank = loose, links[0].id, None if deal.out else giver, bare[deal.item]
            deal.swap, deal.sent = len({left for left, _ in out}) > 1, max(0, -booked[deal.item]) if deal.out else 0
            for _, c, d, other in sides:
                if c.item == deal.item:
                    deal.pay(c, d, other)
            deal.paid = 0 if deal.out and deal.gift else deal.paid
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

    def cost_of(self, link, item):
        out = 0
        for m in link.moves:
            for (c, d), other in zip(ends(m), (m.b, m.a)):
                if c.item == item:
                    out += d if of(c).line == "plant" and of(other).line != "plant" else -d if of(c).element in ("expense", "equity") else 0
        return out

    def worth(self, link, item):
        out = 0
        for m in link.moves:
            for (c, d), other in zip(ends(m), (m.b, m.a)):
                if c.item == item and (of(c).code in ("revenue:goods", "revenue:gain") or of(c).line == "plant" and of(other).line != "plant"):
                    out += d
        return out

    def join(self):
        apart = lambda deal: deal.place and self.close.kind_of(deal.party) in NEAR
        anywhere = {(deal.party, deal.item) for deal in self.every if not apart(deal)}
        for deal in self.every:
            deal.lane = deal.party, deal.item, "" if (deal.party, deal.item) in anywhere else deal.place
        self.part = {deal.lane: deal.lane for deal in self.every}
        for pair in (pair for deal in self.every for pair in deal.pairs):
            old, new = self.part[pair.by.lane], self.part[pair.of.lane]
            self.part = {lane: new if part == old else part for lane, part in self.part.items()}
        self.knots = {self.part_of(deal) for start in self.late for deal in self.deals.get(start, ())}
        priced = lambda deal: not deal.out and deal.gift and not deal.blank and any(map(money, deal.cells))
        for lane in self.part:
            mine = [deal for deal in self.every if deal.lane == lane]
            swapped = any(deal.out and deal.swap for deal in mine) and not all(deal.out for deal in mine)
            lent = any(deal.out and deal.gift for deal in mine) and any(map(priced, mine))
            self.knots |= {self.part_of(mine[0])} if swapped or lent else set()

    def part_of(self, deal):
        return "lane", *self.part[deal.lane]

    def beside(self, start):
        return {self.part_of(deal) for deal in self.deals.get(start, ())}

    def tangled(self, start):
        return start in self.late or bool(self.beside(start) & self.knots if self.deals else False)

    def scattered(self, home):
        for deal in (deal for deal in self.every if deal.out and len({home(c) for c in deal.cells} - {None}) > 1):
            if any(not other.out and other.lane == deal.lane for other in self.every):
                self.knots.add(self.part_of(deal))

    def in_order(self, backs):
        return sorted(backs, key=lambda back: self.rank[back.of])

    def told(self, by):
        return self.in_order(Back(pair.of, pair.units, pair.price) for pair in by.pairs)

    def settle(self):
        time = lambda deal: self.close.book.by_id[deal.start].effective
        for spot, deal in enumerate(sorted((deal for deal in self.every if not deal.loose), key=lambda deal: (time(deal), deal.out, self.rank[deal]))):
            deal.seat = spot, time(deal)
        kept = collections.defaultdict(lambda: (0, 0))
        for pair in (pair for deal in self.every for pair in deal.pairs if deal.lane != pair.of.lane):
            pair.by.fixed = True
            kept[pair.of] = kept[pair.of][0] + pair.units, kept[pair.of][1] + pair.price
        seat = lambda deal: deal.seat
        for lane in self.part:
            shelf = Shelf()
            for deal in self.seated(lane, seat):
                if deal.out:
                    found = self.draw(shelf, deal, deal.units - kept[deal][0], seat)
                    if sums(found)[0] != deal.sent:
                        self.knots.add(self.part_of(deal))
                        found = self.draw(shelf, deal, deal.sent, seat)
                    deal.sends = sums(found)
                    self.undone += [(deal, found)] if found else []
                    self.give(shelf, deal, found, kept[deal])
                else:
                    deal.fixed |= matched(self.draw(shelf, deal, deal.units, seat)) != matched(self.told(deal))
                    self.keep(shelf, deal, self.told(deal), self.told(deal))

    def give(self, shelf, deal, found, kept):
        units, price = sums(found)
        paid = share(deal.paid, units, deal.units)
        shelf.take(found)
        shelf.put(deal, deal.units - units - kept[0], deal.paid - paid - kept[1])
        return Sent(deal, units, price, paid, found)

    def keep(self, shelf, deal, taken, every):
        units, _ = sums(every)
        shelf.take(taken)
        shelf.put(deal, deal.units - units, deal.paid - share(deal.paid, units, deal.units))

    def seated(self, lane, seat):
        return sorted((deal for deal in self.every if deal.lane == lane and seat(deal)), key=lambda deal: (*seat(deal), deal.out, self.rank[deal]))

    def draw(self, shelf, by, units, seat):
        found, now, near = [], seat(by)[1], self.close.kind_of(by.party) in NEAR
        if not by.out and (by.blank > 0 or by.gift):
            return found
        others = [other for other in shelf.left if other.out != by.out]
        for other in sorted(others, key=lambda other: other.lot != by.lot):
            then, (had, paid) = seat(other)[1], shelf.left[other]
            strictly = by.out or by.loose or other.loose or then < now
            if not strictly or now - then > self.close.idle or near and other.place and by.place and other.place != by.place or other.plant != by.plant or by.out and other.gift and not by.gift:
                continue
            some = min(units, had)
            if some > 0:
                units -= some
                found.append(Back(other, some, paid if some == had else share(paid, some, had)))
        return self.in_order(found)

    def turn(self, moved):
        lost, terms, sent = [], [], []
        seat = lambda deal: moved[deal] if deal in moved else deal.seat
        parts = {self.part_of(deal) for deal in moved}
        kept, held = collections.defaultdict(lambda: (0, 0)), collections.defaultdict(list)
        for back, by in ((back, by) for by in self.every if self.part_of(by) in parts and by.fixed and seat(by) for back in self.told(by) if seat(back.of)):
            kept[back.of] = kept[back.of][0] + back.units, kept[back.of][1] + back.price
            held[by].append(back)
        for lane in (lane for lane, part in self.part.items() if ("lane", *part) in parts):
            shelf = Shelf()
            for deal in self.seated(lane, seat):
                if deal.out:
                    row = self.give(shelf, deal, self.draw(shelf, deal, deal.units - kept[deal][0], seat), kept[deal])
                    sent += [row] if not deal.plant and (row.units, row.price) != deal.sends else []
                    continue
                told, own = self.told(deal), held[deal]
                found = self.draw(shelf, deal, sums(told)[0] - sums(own)[0] if deal.fixed else deal.units, seat)
                found = told if not deal.fixed and matched(found) == matched(told) else found
                terms.append((deal, self.in_order(found + own)))
                self.keep(shelf, deal, found, terms[-1][1])
        changed = {row.by for row in sent}
        terms = [(by, found) for by, found in terms if matched(found) != matched(self.told(by)) or changed & {back.of for back in found}]
        renewed = {by for by, _ in terms}
        lost = [pair for by in self.every if self.part_of(by) in parts and (by in renewed or not seat(by)) for pair in by.pairs]
        return lost, [self.renewed(by, found) for by, found in sorted(terms, key=lambda x: (seat(x[0])[0], self.rank[x[0]]))], sent

    def renewed(self, by, backs):
        units, price = sums(backs)
        paid = share(by.paid, units, by.units)
        return Fresh(by, by.units - units, by.paid - paid, 0 if by.giver else paid - price, backs)


def stirs(world):
    return {*world.gains, *(v for v, low in world.lows.items() if low != (0, 0)), *(["without-friends"] if world.guests else [])}


class Follow:
    def __init__(self):
        self.guests, self.faces = collections.Counter(), {}
        self.gains, self.lost, self.sold, self.blind, self.bare, self.things, self.cases = *(collections.Counter() for _ in range(6)), []
        self.terms = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))

    def verdicts(self):
        return {v for sums in (self.gains, self.lost, self.sold) for v, amount in sums.items() if amount} | {v for sums in (self.blind, self.bare) for (v, _), units in sums.items() if units} | {v for world in self.cases for v in stirs(world)} | {"without-friends" for amount in self.guests.values() if amount}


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
        self.began = min((e.effective for e in now.all if opens(e)), default=0)
        self.begins = {v.name: close.began(v.subject) for v in close.board.values() if v.span == "start"}
        if self.starts:
            self.deck = Deck(close, {start for start, deals in self.returns.deals.items() if deals})
            self.deck.sends = {(self.deck.leads.get(deal.start, deal.start), self.home_of(deal)): deal.sends[1] for deal in self.returns.every if deal.sends[0]}
            self.deck.play()
            self.returns.scattered(self.deck.homes.get)
            self.gather()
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
        for deal in self.returns.every:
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
                        beside = {spot for other in group.starts if other != start and touched[other] & touched[start] for spot, _ in bases[other]}
                        self.ways[start] = [way for world in self.worlds[start] for way in self.stands(world, bases[start], beside, self.seen[start], group)]
                for start in group.starts:
                    group.crowd.update({(spot, start): Way(next(world for world in self.worlds[start] if world.adds), spot, False, time) for spot, time in sorted(bases[start], reverse=True)})
        for deal in self.returns.every:
            deal.seat = None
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
        upto = lambda limit: sum(1 for e in group.turns if e.effective <= limit)
        names = {name for e in [*group.turns, *(e for other in mine for world in self.worlds[other] for e in world.adds)] for name in self.names(e)}
        orders = {v for name in names for v in self.close.orders(name)}
        last = upto(seen)
        if adds[0].effective is not None:
            return {(last, seen)}
        floors = [self.floor(group, self.begins[v], True) for v in orders if self.begins[v] is not None and self.begins[v] <= seen]
        floors += [self.floor(group, now.start, False)] if seen > now.start else [(last, seen)]
        floors = [(min(spot, last), min(time, seen)) for spot, time in floors]
        first, since = (min(row[part] for row in floors) for part in (0, 1))
        near = lambda e: self.returns.beside(e.id) & touched or self.deck.meets(e) & touched
        limits = self.limits(start, adds, since, seen)
        found = floors + [(k + 1, group.turns[k].effective) for k in range(first, last) if near(group.turns[k])] + [(max(upto(limit), first), limit) for limit in limits]
        kept = collections.defaultdict(list)
        for spot, time in found:
            kept[spot, sum(1 for limit in limits if limit <= time)].append(time)
        return {(spot, max(times)) for (spot, _), times in kept.items()}

    @functools.lru_cache(None)
    def floor(self, group, since, strictly):
        reached = sum(1 for e in group.turns if e.effective < since or e.effective == since and not strictly)
        opened = [i + 1 for i, e in enumerate(group.turns) if e.effective == self.began and any(map(opens, self.deck.linked(e)))]
        return max([reached, *opened]), max(since, self.began)

    def limits(self, start, adds, after, upto):
        out, close = set(), self.close
        for deal in (deal for deal in self.returns.deals.get(start, ()) if deal.loose):
            for other in self.returns.every:
                if (other.lane, other.out, other.loose) == (deal.lane, not deal.out, False):
                    then = self.book.by_id[other.start].effective
                    out |= {then - close.idle, then + close.idle + 1}
            out |= close.friendly_asks(close.now).turns(deal.item, None, after, upto) if self.priced(deal) else set()
        close.ever_sold()
        moves = [(e, m) for e in adds for m in e.moves]
        for key, (_, units, _) in close.pieces(close.sides_of(moves), sent_in(m for _, m in moves))[0].items():
            out |= close.ever_bids.turns(key[3], close.port(self.book.by_id[start], key[4]), after, upto) if units > 0 else set()
        return sorted(limit for limit in out if after < limit <= upto)

    def priced(self, deal):
        return not deal.out and not deal.giver and self.close.kind_of(deal.party) in TIED

    def favor(self, deal, units, paid, time):
        if not self.priced(deal) or units <= 0 or paid <= 0:
            return {}
        offered, fair, _ = self.close.friendly_asks(self.close.now).given_back(deal.start).take(deal.item, time, units, deal.place, True)
        return {key: amount for key, amount in {("favor", "", ""): max(0, fair - share(paid, offered, units)), ("blind", deal.item, ""): units - offered}.items() if amount}

    def stands(self, world, bases, beside, seen, group):
        if not world.adds:
            return [Way(world)]
        last, first, since = sum(1 for e in group.turns if e.effective <= seen), *(min(row[part] for row in bases) for part in (0, 1))
        rows = {(spot, False, time) for spot, time in bases}
        for spot in beside if world.adds[0].effective is None else ():
            if first <= spot <= last:
                rows |= {(spot, True, time) for time in [time for own, time in bases if own == spot] or [max(since, group.turns[spot - 1].effective if spot else 0)]}
        return [Way(world, *row) for row in sorted(rows)]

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
        for start, (world, spot, late, time) in turned:
            out.cuts |= world.cuts
            out.placed += [(spot, late, time, e) for e in world.adds] if spot is not None else []
            for deal in self.returns.deals.get(start, ()):
                if world.gone:
                    moved[deal] = None
                if spot is not None and deal.loose:
                    moved[deal] = 4 * spot + late, time
        lost, fresh, sent = self.returns.turn(moved) if moved else ([], [], [])
        given = {}
        for row in fresh:
            free = {("bare", row.by.item, self.book.by_id[row.by.start].at["purpose"]): row.units} if row.by.giver and row.units > 0 else {}
            given[row.by] = free or self.favor(row.by, row.units, row.cost, (moved.get(row.by) or row.by.seat)[1]), row.units
        for start, (world, spot, late, time) in turned:
            for deal in self.returns.deals.get(start, ()) if spot is not None else ():
                if deal.loose and not deal.out and deal not in given:
                    given[deal] = self.favor(deal, deal.units, deal.paid, time), deal.units
                    came = [(e.id, i) for e in world.adds for i, m in enumerate(e.moves) if of(m.a).code in CAME and of(m.b).element == "held" and told(m.a) == deal.item and not blank(m.a)]
                    out.gifts.update({key: given[deal][0] for key in came[:1]})
        out.cuts |= {(pair.link.id, i) for pair in lost for i in range(len(pair.link.moves))}
        for deal in (row.by for row in [*fresh, *sent]):
            for link in self.close.chains[deal.start]:
                out.drops |= {(link.id, i) for i, m in enumerate(link.moves) if deal.item in (told(m.a), told(m.b))}
        for i, row in enumerate(sent):
            deal, home = row.by, self.home_of(row.by)
            assert home and self.deck.shelves.get(home)
            goods = next(c for c in sorted(deal.cells, key=sort_key) if not money(c))
            out.sent[deal.first if deal.loose else deal.start].append(Parting(i, home, deal.start, deal.units, row.units, row.price, (self.deck.shelves[home], goods), self.marks(deal.item, row.backs, given),
                self.book.by_id[deal.start].at["purpose"], deal.gift and deal.units > row.units))
        for row in fresh:
            deal, e, tags = row.by, self.book.by_id[row.by.start], given[row.by][0]
            backs = [(sale.start, deal.item, units) for sale, units, _ in row.backs]
            out.fresh[deal.first if deal.loose else deal.start].append(Came(self.home_of(deal), row.units, row.cost, e.at["purpose"], tags, backs))
        return out, lost, fresh, sent

    def marks(self, item, backs, given):
        out = {}
        for back in backs:
            brought, units = given.get(back.of) or self.deck.brought(back.of.start, item)
            for key, amount in brought.items():
                part = signed(amount, back.units, units)
                added(out, {key: part} if part else {})
        return out

    def home_of(self, deal):
        return next((self.deck.homes[c] for c in sorted(deal.cells, key=sort_key) if self.deck.homes[c]), None)

    def run(self, group, turned):
        change, *found = self.change(group, turned)
        return Run(self.deck, group.homes, change).play(group.turns), change, *found

    @functools.lru_cache(None)
    def follow(self, group, key):
        out, turned = Follow(), [(start, self.ways[start][way - 1]) for start, way in zip(group.starts, key) if way]
        if not turned:
            return out
        run, change, lost, fresh, sent = self.run(group, turned)
        gone, placed = {start for start, (world, *_) in turned if world.gone}, {e.id for *_, e in change.placed}
        ways, loose = dict(turned), collections.defaultdict(dict)
        for pair in lost:
            loose[pair.of.start][pair.link.id] = pair.link
            if not pair.of.gift:
                self.term(out, pair.of.start, pair.of.item, paid=pair.price, units=pair.units, cost=self.returns.cost_of(pair.link, pair.of.item))
        for start in {*ways, *loose} - gone:
            kept = self.kept(start, ways.get(start))
            left = [(e, m) for e, m in kept if e.id not in loose[start]]
            out.faces[start] = self.close.face(left)
            if loose[start]:
                out.cases.append(self.close.freed(list(loose[start].values()), kept, left))
        for deal in {row.by for row in [*fresh, *sent] if row.by.start not in gone and not loose[row.by.start]}:
            kind = self.close.kind_of(deal.party)
            out.faces[deal.start] = Face(kind == "related", deal.party if kind == "unknown" else None, 0)
        for key in sorted(key for key in {*run.legs, *group.legs} if key[0] >= 0):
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
            self.trade(out, row, {row.by for row in sent})
        for (source, home), cost in run.hauls.items():
            for own, sign in ((source, 1), (home, -1)):
                out.things[self.close.thing_of(self.deck.shelves[own])] += sign * cost
        for i, row in enumerate(sent):
            self.part(out, row, *(run.legs[-1 - 3 * i - k, 0] for k in range(3)), sums(back for other in fresh for back in other.backs if back.of == row.by))
        for start, way in turned:
            if way.spot is not None and any(of(m.b).code == "out:sold" and self.close.kind_of(m.b.party) not in NEAR for e in way.world.adds for m in e.moves):
                out.terms[start] = out.terms[start]
        for start, terms in out.terms.items():
            e, deals = self.book.by_id[start], self.returns.deals.get(start)
            buyer = deals[0].party if deals else e.at["party"]
            if start in gone or self.close.kind_of(buyer) not in ("related", "unknown"):
                continue
            way, kept = ways.get(start, Way(None)), self.kept(start, ways.get(start))
            time = way.time if way.spot is not None else kept[0][0].time or 0
            out.cases.append(self.close.anew(start, kept, self.facing(out, start), Anew(time, buyer, e.at["place"], e.at["purpose"], terms)))
        return out

    def kept(self, start, way):
        world = way.world if way else None
        stands = [e for e in self.close.chains[start] if e.id in self.close.now.ids or world and e in world.adds]
        return [(e, m) for e in stands for i, m in enumerate(e.moves) if not world or (e.id, i) not in world.cuts]

    def facing(self, out, start):
        if start not in out.faces:
            out.faces[start] = self.close.face(self.kept(start, None))
        return out.faces[start]

    def count_apart(self, out, spot, amount):
        face = self.facing(out, spot[4])
        if spot[0] and amount and not face.friendly:
            out.gains["without-friends"] += amount
            if face.party is not None:
                out.guests["out", face.party] -= amount

    def term(self, out, start, item, **more):
        for name, amount in more.items():
            if amount:
                out.terms[start][item][name] += amount

    def reach(self, sums, posts, sign):
        for v, amount in self.close.effects(posts, sign)[0].items():
            sums[v] += amount

    def spot(self, e, end=None):
        during = e in self.close.now.loose or e.effective > self.close.now.start
        return during, None, end and end.purpose or e.at["purpose"], end and end.place or e.at["place"], self.book.starts[e.id]

    def named(self, spot, whole=True):
        during, _, purpose, place, _ = spot
        found = self.close.orders(purpose) if not during else self.close.named(purpose, place) if whole else self.close.paying(purpose, place)
        return [v for v in found if v in self.close.board]

    def shift(self, out, spot, c, delta):
        self.reach(out.gains, [Touch(c, delta, spot[0], True)], 1)
        self.count_apart(out, spot, -delta if earning(c) else 0)
        if of(c).element == "asset":
            out.things[self.close.thing_of(c)] -= delta

    def store(self, out, spot, shelf, delta):
        if shelf is None:
            out.gains["solvent"] += delta
        else:
            self.shift(out, spot, shelf, delta)

    def charge(self, out, spot, line, amount):
        for v in self.named(spot):
            if v == "without-friends":
                self.count_apart(out, spot, amount)
            elif v != "repeats" or self.close.now.repeats(line_at(line)):
                out.gains[v] += amount

    def sells(self, out, spot, amount):
        during, purpose = spot[0], spot[2]
        for name in self.close.up("purpose", purpose) if purpose else ():
            if f"pays:purpose:{name}" in self.close.board and (during or self.close.lives(name)):
                out.sold[f"pays:purpose:{name}"] += amount

    def waive(self, out, spot, deal, amount):
        self.sells(out, spot, amount)
        e = self.book.by_id[deal.start]
        lately = ["solvent", "pays-debts"] if e.effective is None or self.close.lately(e) else []
        for v in self.named(spot, False) + lately if self.close.kind_of(deal.party) not in NEAR else ():
            out.lost[v] += amount

    def gain(self, out, spot, amount):
        self.charge(out, spot, "disposal-gains", amount)
        self.sells(out, spot, amount)

    def terms(self, e, item):
        price = 0
        for c, d in (end for link in self.deck.linked(self.deck.leading(e)) for m in link.moves for end in ends(m)):
            price -= d if c.item == item and of(c).code in ("revenue:gain", "expense:other") else 0
        return price

    def read(self, out, was, leg):
        m, homes, cost = leg.row.move, self.deck.homes, leg.cost - leg.booked
        end, sign = (m.b, 1) if homes[m.b] is None else (m.a, -1)
        spot, code, start = self.spot(leg.row.entry, end), of(end).code, self.book.starts[leg.row.entry.id]
        for c, delta in ((m.a, -cost), (m.b, cost)) if money(m.a) and cost else ():
            self.shift(out, spot, c, delta)
        if code == "expense:goods" and self.close.kind_of(end.party or leg.row.entry.at["party"]) not in NEAR:
            self.term(out, start, end.item, cost=sign * cost)
        if homes[end] is not None:
            return
        if sign > 0 and code in CAME:
            price = leg.booked + self.terms(leg.row.entry, told(end))
            self.store(out, spot, self.deck.shelves.get(homes[m.a]), -cost)
            gain = max(0, price - leg.cost) - max(0, price - leg.booked)
            self.gain(out, spot, gain)
            self.term(out, start, told(end), gain=gain)
            self.charge(out, spot, "other-costs", max(0, leg.booked - price) - max(0, leg.cost - price))
            left = dict(leg.tags)
            added(left, was.tags if was else {}, -1)
            self.mark(out, spot, "out:used", end.party, spot[2], 1, left)
            return
        missing = code == "out:missing"
        given = code == "out:given" and self.close.kind_of(end.party) in TIED
        if not money(m.a) and cost:
            self.store(out, spot, self.deck.shelves.get(homes[m.a if sign > 0 else m.b]), -sign * cost)
            if code in LINES and not given:
                self.charge(out, spot, LINES[code], -sign * cost)
            if code == "out:sold" and self.close.kind_of(end.party or leg.row.entry.at["party"]) not in NEAR:
                self.term(out, start, told(end), cost=sign * cost)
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
        self.mark(out, spot, code, end.party, spot[2], sign, tags)

    def mark(self, out, spot, code, party, named, sign, tags):
        given, missing = code == "out:given" and self.close.kind_of(party) in TIED, code == "out:missing"
        for (mark, name, who), units in tags.items() if code in GONE else ():
            if mark == "bare" and not given:
                for v in self.named(spot):
                    out.bare[v, name] += sign * units
                for v in self.owned(spot, named, who) if code in ("out:lost", "out:missing") else ():
                    out.bare[v, name] += sign * units
            elif mark != "bare" and not missing:
                apart = ["without-friends"] if spot[0] and not self.facing(out, spot[4]).friendly else []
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

    def part(self, out, row, back, plain, goods, taken):
        deal, close = row.by, self.close
        spot, home = self.spot(self.book.by_id[deal.start]), self.home_of(deal)
        links = [e for e in close.chains[deal.start] if (e in close.now.loose if deal.loose else e.id in close.now.ids and not lends(e))]
        for c, d in (end for e in links for m in e.moves for end in ends(m) if money(end[0]) and end[0].item == deal.item):
            self.shift(out, spot, c, -d)
            if of(c).code in ("revenue:goods", "revenue:gain"):
                self.sells(out, spot, d)
            name = {"revenue:goods": "paid", "revenue:gain": "gain", "expense:goods": "cost"}.get(of(c).code)
            self.term(out, deal.start, deal.item, **{name: -d if name == "cost" else d} if name else {})
        self.store(out, spot, self.deck.shelves.get(home), -back.cost - plain.cost)
        price, sales = (row.price, 0) if deal.gift else (row.paid, deal.paid - row.paid - taken[1])
        gain = max(0, price - back.cost)
        self.term(out, deal.start, deal.item, gain=gain, **{} if deal.gift else {"paid": sales, "cost": plain.cost, "units": deal.sent - row.units - taken[0]})
        self.charge(out, spot, "sales", sales)
        self.sells(out, spot, sales)
        self.gain(out, spot, gain)
        self.charge(out, spot, "other-costs", -max(0, back.cost - price))
        if not deal.gift or close.kind_of(deal.party) not in TIED:
            self.charge(out, spot, "aid-given" if deal.gift else "cost-of-sales", -plain.cost - (price if deal.gift else 0))
        self.mark(out, spot, "out:given" if deal.gift else "out:sold", deal.party, "", 1, goods.tags)
        self.mark(out, spot, "out:used", deal.party, "", 1, back.tags)

    def trade(self, out, row, parted_too):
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
        self.waive(out, spot, deal, waived)
        self.charge(out, spot, "other-costs" if row.more > 0 else "disposal-gains", -row.more)
        for sale, units, price in (back for back in row.backs if back.of not in parted_too):
            then = self.spot(self.book.by_id[sale.start])
            self.term(out, sale.start, sale.item, **{} if sale.gift else {"paid": -price, "units": -units})
            for c, amount in parted(sale.takes, price):
                self.shift(out, then, c, amount)
                for name in close.up("purpose", c.purpose) if of(c).code == "revenue:goods" else ():
                    if f"pays:purpose:{name}" in close.board and (then[0] or close.lives(name)):
                        out.sold[f"pays:purpose:{name}"] -= amount

    def lead(self, start, way):
        return way if way and (self.ways[start][way - 1].spot is not None or self.ways[start][way - 1].world.cuts) else 0

    def allows(self, start, way, v):
        world, spot, _, time = self.ways[start][way - 1]
        if not world.adds or v in self.own[start]:
            return True
        seen, group, begins = self.seen[start], self.group.get(start), self.close.now.start
        after = lambda since, strictly: spot is None or spot >= self.floor(group, since, strictly)[0] and time >= min(self.floor(group, since, strictly)[1], seen)
        if v in self.begins:
            return self.begins[v] is not None and seen >= self.begins[v] and after(self.begins[v], True)
        if seen > begins:
            return after(begins, False)
        return self.close.board[v].span == "end" and (spot is None or spot == sum(1 for e in group.turns if e.effective <= seen))

    @functools.lru_cache(None)
    def in_world(self, start, way, v, side):
        world = self.ways[start][way - 1][0]
        guests = world.guests if v == "without-friends" else {}
        if side == "high":
            return *world.gains.get(v, (0, 0)), {}, guests
        return *(world.lows.get(v, (0, 0)) or (0, 0)), world.takes(v), guests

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
        for guests in (follow.guests, *(world.guests for world in follow.cases)) if v == "without-friends" else ():
            for key, more in guests.items():
                bags[key] = bags.get(key, 0) + more
        return amount, sold, takes, bags

    def tally(self, v, side, hand, lean=(None, 0)):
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
        for party in {name for mark, name in bags if mark in ("out", "owes")} | {lean[0]} - {None}:
            was = self.close.guests()[party]
            out, owes = was[0] + bags["out", party], was[1] + bags["owes", party]
            sides = [out, 0] if side == "high" else [out, -owes, 0]
            best = max if side == "high" else min
            amount += (sides[lean[1]] if party == lean[0] else best(sides)) - best([was[0], 0] if side == "high" else [was[0], -was[1], 0])
        for (mark, name), units in bags.items():
            if mark == "blind" and units > 0:
                amount = None
            if mark == "bare" and amount is not None:
                before = self.close.ladder.taken[v, name]
                steps = [0 if units <= 0 else self.close.dearest(name, units) for units in (before + units, before)]
                amount = (amount if units < 0 else None) if None in steps else amount - steps[0] + steps[1]
        return amount, sold, takes

    def answer(self, v, side, hand, others, sales=False, lean=(None, 0)):
        amount, sold, takes = self.tally(v, side, hand, lean)
        if side == "high":
            return (True, -sold, -amount) if sales else (True, -amount, -sold)
        if amount is None:
            return (True, sold, 0) if sales else (False, 0, 0)
        spare = sum(self.close.spared(v, thing, undone, others.get(thing, 0)) - self.close.spared(v, thing, 0, others.get(thing, 0)) for thing, undone in takes.items())
        return (True, sold, amount + spare) if sales else (True, amount + spare, sold)

    def begin(self, start, none, v):
        ways = self.ways[start]
        if none:
            return next((i + 1 for i, (world, *_) in enumerate(ways) if not world.adds), 0)
        return next((i + 1 for i, (world, *_) in enumerate(ways) if world.adds and self.allows(start, i + 1, v)), 0)

    def worst(self, v, side, starts, others, moved, sales=False):
        met, view = EVEN, lambda hand: self.answer(v, side, hand, others, sales)
        for none in (False, True):
            hand = {start: self.begin(start, none, v) for start in starts}
            now = view(hand)
            while True:
                ways = {start: [way for way in range(len(self.ways[start]) + 1) if way != hand[start] and (not way or self.allows(start, way, v))] for start in starts}
                alone = {(start, way): view({**hand, start: way}) for start in starts for way in ways[start]}
                moved |= {start for (start, _), found in alone.items() if found != now}
                worse = {start: min(((alone[start, way], way) for way in ways[start]), default=(now, 0)) for start in starts}
                turned = {**hand, **{start: way for start, (found, way) in worse.items() if found < now}}
                both, pair = now, {}
                for i, one in enumerate(starts):
                    for other in (other for other in starts[i + 1:] if self.group.get(one) and self.group.get(one) is self.group.get(other)):
                        for own in ways[one]:
                            for then in ways[other]:
                                found = view({**hand, one: own, other: then})
                                moved |= {start for start, left in ((other, alone[one, own]), (one, alone[other, then])) if found != left}
                                both, pair = (found, {one: own, other: then}) if found < both else (both, pair)
                for party in self.hosts(starts) if v == "without-friends" else ():
                    for piece in range(2 if side == "high" else 3):
                        measure = lambda changed: self.answer(v, side, {**hand, **changed}, others, lean=(party, piece))[:2]
                        base = measure({})
                        leaning = {start: min((found for found in ((measure({start: way}), way) for way in ways[start]) if found[0][0]), default=(base, 0)) for start in starts} if base[0] else {}
                        leaning = {start: way for start, (found, way) in leaning.items() if found < base}
                        found = view({**hand, **leaning})
                        if len(leaning) > 1:
                            moved |= {start for start in leaning if view({**hand, **leaning, start: hand[start]}) != found}
                            both, pair = (found, leaning) if found < both else (both, pair)
                met, after = min([met, now, both, *alone.values()]), view(turned)
                hand, after = ({**hand, **pair}, both) if both < after else (turned, after)
                if after >= now:
                    break
                now = after
        return met

    @functools.lru_cache(None)
    def lone_guests(self, start):
        found = [(world.guests, self.alone(start, i + 1)) for i, (world, *_) in enumerate(self.ways[start])]
        bags = [guests for guests, _ in found] + [bag for _, key in found if key for follow in [self.follow(*key)] for bag in (follow.guests, *(world.guests for world in follow.cases))]
        return {name for bag in bags for _, name in bag}

    def hosts(self, starts):
        return sorted({name for start in starts for name in self.lone_guests(start)})

    def alone(self, start, way):
        group = self.group.get(start)
        return (group, tuple(self.lead(start, way) if other == start else 0 for other in group.starts)) if group and self.lead(start, way) else None

    def together(self, v, others):
        touched = [start for start in self.starts if any(v in stirs(world) for world in self.worlds[start]) or start in self.group and v in self.stirred(self.group[start])]
        if not touched:
            return None
        lost = any(v in wide for wide in self.left.values())
        endless = lost or any(world.lows.get(v, 0) is None for start in touched for world in self.worlds[start])
        moved = {start for start in touched if any(v in stirs(world) for world in self.worlds[start])}
        low = EVEN if endless else self.worst(v, "low", touched, others, moved)
        high = EVEN if lost else self.worst(v, "high", touched, others, moved)
        sold = [-self.worst(v, side, touched, others, moved, True)[1] if self.close.pays(v) and not lost else 0 for side in ("low", "high")]
        return moved, low[1] if low[0] else None, -high[1], *sold

    @functools.lru_cache(None)
    def stirred(self, group):
        keys = [self.alone(start, way + 1)[1] for start in group.starts for way in range(len(self.ways[start])) if self.alone(start, way + 1)]
        first = lambda start, none: next((i + 1 for i, (world, *_) in enumerate(self.ways[start]) if bool(world.adds) != none), 0)
        keys += [tuple(self.lead(start, first(start, none)) for start in group.starts) for none in (False, True)]
        return self.wide(group, group.starts).union(*(self.follow(group, key).verdicts() for key in keys))

    def found(self, start, v):
        low, high, sales = (EVEN, None), (EVEN, None), []
        for k, (world, *_) in enumerate(self.ways[start]):
            if not self.allows(start, k + 1, v):
                continue
            up, more, _ = self.tally(v, "high", {start: k + 1})
            sales.append((self.tally(v, "low", {start: k + 1})[1], more, k) if self.close.pays(v) else (0, 0, k))
            high = ((True, up, more), k) if (True, up, more) > high[0] else high
            if world.lows.get(v, 0) is not None:
                down, price, _ = self.tally(v, "low", {start: k + 1})
                worst = (False, 0, 0) if down is None else (True, down, price)
                low = (worst, k) if worst < low[0] else low
        few, most = min(sales, key=lambda x: (x[0], x[2]), default=(0, 0, 0)), max(sales, key=lambda x: (x[1], -x[2]), default=(0, 0, 0))
        return low, high, (-few[0], few[2]) if few[0] < 0 else (0, None), (most[1], most[2]) if most[1] > 0 else (0, None)
