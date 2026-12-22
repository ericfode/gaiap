"""The second close on deals with friends and strangers, and on what came in without a price"""

import collections
import copy
import functools
import itertools

from close_reference import CHART, GONE, LEAVES, big, earning, ends, followed, good, head, head_of, is_contract, of, real, share, sort_key, word

SALES = ("revenue:goods", "revenue:service", "revenue:interest")
SERVED = tuple(f"expense:{name}" for name in "fuel supplies upkeep labor fee freight premium interest other".split())
THINGS = ("stock", "work-in-progress", "plant", "rights")
MAKES = ("in:made", "in:mined", "in:salvaged", "in:looted")
CAME = ("in:bought", "in:given")
TIED = ("related", "member", "self")
NEAR = ("independent", "autonomous", "authority")
KINDS = (*TIED, "unknown")
WAYS = {"out:sold": "sold", "out:used": "used", "out:lost": "lost", "out:given": "given"}
Purchase = collections.namedtuple("Purchase", "kind given plant item party place purpose units paid parts here arrivals trail")
Part = collections.namedtuple("Part", "by units paid priced fair far", defaults=(0, 0, 0))


def divided(amount, weights):
    marks = [(2 * amount * upto + sum(weights)) // (2 * sum(weights)) for upto in itertools.accumulate(weights)]
    return [b - a for a, b in zip([0, *marks], marks)]


def upto(amount, units, whole):
    return amount if units == whole else share(amount, units, whole)


def goes(m):
    for here, there, sign in ((m.a, m.b, 1), (m.b, m.a, -1)):
        if of(here).element == "held" and of(there).code in CAME and real(there):
            return good(there.unit)[0], sign * m.amount
    return None, 0


def sent_in(moves):
    nets = collections.Counter()
    for item, units in map(goes, moves):
        nets[item] += units
    return {item for item, units in nets.items() if units > 0}


def sent(entries):
    return sent_in(m for e in entries for m in e.moves)


def compared(part):
    return share(part.paid, part.priced, part.units) if part.priced else 0


def in_parts(amount, weights):
    whole, came, told = sum(weights), 0, 0
    for weight in weights:
        came += weight
        total = upto(amount, came, whole)
        yield total - told
        told = total


def signed(amount, units, whole):
    return amount if units >= whole else (1 if amount > 0 else -1) * share(abs(amount), units, whole)


def split_up(units, paid, backs):
    out = []
    for back in backs:
        by, left, price = back
        some = min(left, units)
        if some > 0:
            own = upto(price, some, left)
            back[1:] = left - some, price - own
            units, paid = units - some, paid - own
            out.append(Part(by, some, own))
    return [Part(None, units, paid), *out]


def both(steps):
    sums = collections.defaultdict(lambda: [0, 0])
    for e, money, units in steps:
        sums[e] = [sums[e][0] + money, sums[e][1] + units]
    return followed((e, abs(money) + abs(units)) for e, (money, units) in sums.items())


class Offers:
    def __init__(self, close, side, known):
        self.fresh, self.way = close.fresh, -1 if side == "bid" else 1
        self.quotes = [{"item": q["item"], "place": q["place"], "price": int(q["price"]), "at": int(q["atMs"]), "left": int(q["depth"])}
                       for q in close.p.get("quotes", []) if q["side"] == side and int(q.get("depth") or 0) and int(q["atMs"]) <= known]
        self.whose, self.served = None, collections.defaultdict(collections.Counter)

    def given_back(self, whose):
        out = copy.copy(self)
        out.quotes = [{**q, "left": q["left"] + self.served[whose][i]} for i, q in enumerate(self.quotes)]
        out.served = collections.defaultdict(collections.Counter)
        return out

    def nearest(self, item, places, time):
        out = []
        for spot in places:
            here = [q for q in self.quotes if (q["item"], q["place"]) == (item, spot)]
            near = min((q["at"] for q in here), key=lambda at: (abs(at - time), at), default=None)
            out.append(sorted((q["price"], q["left"]) for q in here if q["at"] == near and abs(near - time) <= self.fresh))
        return out

    def turns(self, item, place, after, upto):
        places = sorted({q["place"] for q in self.quotes if q["item"] == item and (place is None or q["place"] == place)})
        times = sorted({q["at"] for q in self.quotes if q["item"] == item and q["place"] in places})
        marks = {mark for at in times for mark in (at - self.fresh, at + self.fresh + 1)} | {(a + b) // 2 + 1 for a in times for b in times if a < b}
        out, was = set(), self.nearest(item, places, after)
        for mark in sorted(mark for mark in marks if after < mark <= upto):
            now = self.nearest(item, places, mark)
            out |= {mark} if now != was else set()
            was = now
        return out

    def take(self, item, time, units, place, elsewhere):
        home = self.near(item, time, units, [place])
        away = self.near(item, time, units - home[0], sorted({q["place"] for q in self.quotes if q["item"] == item} - {place})) if elsewhere else (0, 0)
        return home[0] + away[0], home[1] + away[1], away[0]

    def near(self, item, time, units, places):
        ready = []
        for spot in places:
            here = [q for q in self.quotes if (q["item"], q["place"]) == (item, spot)]
            if not here:
                continue
            near = min((q["at"] for q in here), key=lambda at: (abs(at - time), at))
            if abs(near - time) <= self.fresh:
                ready += [q for q in here if q["at"] == near]
        left, worth = units, 0
        for q in sorted(ready, key=lambda q: self.way * q["price"]):
            part = min(q["left"], left)
            q["left"] -= part
            self.served[self.whose][next(i for i, own in enumerate(self.quotes) if own is q)] += part
            left -= part
            worth += part * q["price"]
        return units - left, worth


class Deal:
    def __init__(self, way):
        self.sign = 1 if way == "sold" else -1
        self.units = self.paid = self.priced = self.far = self.compared = self.independent = self.gained = self.over = self.cost = self.stays = 0
        self.trail, self.bills = [], []

    def better(self):
        return self.sign * (self.compared - self.independent)

    def book(self, paid, units, priced, fair, far):
        self.paid += paid
        if units > 0:
            compared = share(paid, priced, units)
            self.units, self.priced, self.compared, self.independent = self.units + units, self.priced + priced, self.compared + compared, self.independent + fair
            self.gained += max(0, self.sign * (compared - fair))
            self.far += far
            self.over += max(0, paid - fair)
        else:
            back = min(-units, self.units)
            faced, self.over = share(self.priced, back, self.units), self.over - share(self.over, back, self.units)
            for key in ("far", "compared", "independent", "gained"):
                setattr(self, key, getattr(self, key) - share(getattr(self, key), faced, self.priced))
            self.units, self.priced = self.units - back, self.priced - faced
            if units == 0 or paid > 0:
                self.over = max(0, self.over + paid)
            if units == 0 and self.priced:
                change = share(abs(paid), self.priced, self.units) * (1 if paid > 0 else -1)
                self.compared += change
                self.gained = max(0, self.gained + min(0, self.sign * change))
        self.gained = max(self.gained, self.better())

    def release(self, cost, units, priced, fair):
        self.cost += cost
        more = max(0, share(cost, priced, units) - fair) if units > 0 else -share(self.stays, min(-units, self.units), self.units)
        self.stays += more
        return more

    def prices(self):
        return (self.gained, self.gained - self.better()) if self.priced else (0, 0)

    def above(self):
        return max(0, min(self.paid, max(self.over, self.paid - self.independent))) if self.sign > 0 else 0


class Deals:
    def kind_of(self, party):
        return self.kinds.get(party, "unknown")

    def station(self, place):
        places = {p["id"]: p for p in self.p["places"]}
        at = places.get(place)
        for _ in places if at else ():
            if at["kind"] == "ship" or at["kind"] != "station" and at["parent"] and self.kinds.get(at["parent"]) == "member":
                return ""
            if at["kind"] == "station":
                return at["id"]
            if not places.get(at["parent"]):
                break
            at = places[at["parent"]]
        return place

    def port(self, e, *places):
        return next((station for station in map(self.station, [*places, e.at["place"]]) if station), "")

    def odd(self, cell, codes):
        return of(cell).code in codes and self.dealing(cell) in ("related", "unknown")

    @functools.lru_cache(None)
    def ever_sold(self):
        out = collections.defaultdict(lambda: None)
        self.ever_bids = self.sales(out, self.now.all)
        return dict(out)

    @functools.lru_cache(None)
    def trades(self):
        out = collections.defaultdict(lambda: None)
        self.sales(out, self.now.during)
        self.services(out)
        for b in self.purchases(self.now):
            kept = b.parts[0]
            if b.here and (kept.units or len(b.parts) == 1):
                row = self.row(out, ("brought-in" if b.given else "bought", head_of("plant" if b.plant else "stock", "asset"), b.party, b.item, b.place, b.purpose))
                row.book(kept.paid, kept.units, kept.priced, kept.fair, kept.far)
                row.trail += b.trail
        return dict(out)

    def row(self, out, key):
        out[key] = out[key] or Deal(key[0])
        return out[key]

    def sides(self, entries):
        for e in entries:
            for i, m in enumerate(e.moves):
                for (c, d), other in zip(ends(m), (m.b, m.a)):
                    yield e, i, c, d, other

    def handed(self, c, other):
        return (of(other).code, of(c).code) == ("held:service", "out:sold") and real(c) and self.kind_of(c.party) in ("related", "unknown")

    def gains(self, c):
        return self.odd(c, ("revenue:gain",))

    def won(self, c, other, home):
        settles = of(other).element in ("asset", "liability", "equity") and of(other).line not in THINGS
        return self.gains(c) and (of(other).code == "liability:borrowed" or c.item in home and settles)

    def sales(self, out, entries, look=None):
        now = look or self.now
        bids, done = Offers(self, "bid", now.known), set()
        for e in entries:
            start = self.book.starts[e.id]
            if start in done or not any(self.odd(c, SALES) or self.handed(c, other) or self.gains(c) for _, _, c, _, other in self.sides([e])):
                continue
            done.add(start)
            bids.whose = start
            links = [x for x in self.deals(now)[start] if x in entries]
            pieces, steps = self.pieces(self.sides(links), sent(links))
            for key, step in steps:
                self.row(out, key).trail.append(step)
            for key in sorted(pieces):
                paid, units, cost = pieces[key]
                before, offers = out[key].above(), bids.take(key[3], e.effective, units, self.port(self.book.by_id[start], key[4]), False) if units > 0 else (0, 0, 0)
                stays = out[key].release(cost, units, *offers[:2])
                out[key].book(paid, units, *offers)
                out[key].bills.append((start, paid, out[key].above() - before, stays))
        return bids

    def pieces(self, sides, home):
        parts, pieces, ships, steps = list(sides), {}, {}, []
        plant, goods = head_of("plant", "asset"), head_of("sales", "revenue")
        for x, _, c, d, other in parts:
            if self.odd(c, SALES) or self.won(c, other, home):
                key = ("sold", head(c), c.party, c.item, c.place, c.purpose)
                steps.append((key, (x, -d, 0)))
                pieces.setdefault(key, [0, 0, 0])[0] -= d
            if self.handed(c, other):
                key = ("sold", plant, c.party, good(c.unit)[0], c.place, c.purpose)
                steps.append((key, (x, 0, d)))
                pieces.setdefault(key, [0, 0, 0])[1] += d
                ships[(c.lot, "" if c.lot else key[3])] = key
        for x, _, c, d, other in parts:
            if of(c).code == "out:sold" and real(c):
                key = self.same_station(pieces, x, ("sold", goods, c.party, good(c.unit)[0], c.place, c.purpose))
                if key in pieces:
                    pieces[key][1] += d
                    steps.append((key, (x, 0, d)))
            cost = self.same_station(pieces, x, ("sold", goods, c.party, c.item, c.place, c.purpose)) if of(c).code == "expense:goods" else None
            if cost in pieces:
                pieces[cost][2] += d
            key = ships.get((c.lot, "" if c.lot else c.item))
            if key and (of(c).line == "plant" or of(c).code == "revenue:gain") and of(other).line != "plant":
                pieces[key][2] -= d if of(c).line == "plant" else 0
                if not earning(other):
                    pieces[key][0] -= d
                    steps.append((key, (x, -d, 0)))
        return pieces, steps

    def same_station(self, pieces, e, key):
        station, apart = self.port(e, key[4]), lambda k: (*k[:4], *k[5:])
        near = [other for other in sorted(pieces) if apart(other) == apart(key) and self.port(e, other[4]) == station]
        return key if key in pieces or not station or not near else near[0]

    def services(self, out):
        settles = lambda c: of(c).element in ("asset", "liability", "equity") and of(c).line not in THINGS
        for e, _, c, d, other in self.sides(self.now.during):
            if self.odd(c, SERVED) and (of(other).code in SERVED or settles(other)):
                row = self.row(out, ("bought", head(c), c.party, c.item, c.place, c.purpose))
                row.paid += d
                row.trail.append((e, d, 0))

    @functools.lru_cache(None)
    def purchases(self, look):
        pools, done, out = {True: Offers(self, "ask", look.known), False: Offers(self, "ask", look.known)}, set(), []
        came = lambda c: of(c).code in CAME and real(c)
        went, _ = self.gone_home(look)
        for e in look.all:
            start = self.book.starts[e.id]
            if start in done or not e.touches(lambda c: came(c) and self.kind_of(c.party) in KINDS):
                continue
            done.add(start)
            rows, paid, arrivals, trails, plant = collections.Counter(), collections.Counter(), collections.defaultdict(list), collections.defaultdict(list), set()
            for x, i, c, d, other in self.sides(self.deals(look)[start]):
                if came(c):
                    item = good(c.unit)[0]
                    rows[(item, of(c).code == "in:given", c.party, c.place, c.purpose)] -= d
                    trails[item].append((x, 0, -d))
                    if d < 0 and of(other).element == "held":
                        arrivals[item].append((x, i, -d))
                        plant |= {item} if of(other).code == "held:service" else set()
                inside = lambda c: of(c).line in ("stock", "plant")
                if inside(c) and of(other).element != "expense" and not (inside(other) and other.item == c.item):
                    paid[c.item] += d
                    trails[c.item].append((x, d, 0))
            whole = collections.Counter()
            for (item, *_), units in rows.items():
                whole[item] += units
            told, backs = collections.Counter(), {item: [[w.by, w.units, w.price] for w in went if (w.of, w.item) == (start, item)] for item in whole}
            for item, given, party, place, purpose in sorted(rows):
                units, before = rows[item, given, party, place, purpose], upto(paid[item], told[item], whole[item]) if told[item] else 0
                told[item] += units
                price = upto(paid[item], told[item], whole[item]) - before
                kind, here, parts = self.kind_of(party), e.effective > look.start, split_up(units, price, backs[item])
                if kind not in KINDS:
                    continue
                if units > 0 and price > 0:
                    pool, station = pools[kind in TIED], self.port(self.book.by_id[start], place)
                    pool.whose = start
                    parts[0] = parts[0]._replace(**dict(zip(("priced", "fair", "far"), pool.take(item, e.effective, parts[0].units, station, True))))
                    aside = copy.deepcopy(pool) if len(parts) > 1 else None
                    parts[1:] = [part._replace(**dict(zip(("priced", "fair", "far"), aside.take(item, e.effective, part.units, station, True)))) for part in parts[1:]]
                home = [(self.book.by_id[part.by], -part.paid, -part.units) for part in parts[1:]]
                out.append(Purchase(kind, given, item in plant, item, party, place, purpose, units, price, parts, here, arrivals[item], trails[item] + home))
        vars(self).setdefault("left_by_friends", {})[look] = pools[True]
        return out

    def friendly_asks(self, look):
        self.purchases(look)
        return self.left_by_friends[look]

    @functools.lru_cache(None)
    def gifts(self, look):
        gifts = self.unmarked(look)
        for b in self.purchases(look):
            for part in b.parts if b.kind in TIED and b.units > 0 and b.paid > 0 else ():
                self.hand(look, gifts, b, part, "", max(0, part.fair - compared(part)))
                self.hand(look, gifts, b, part, b.item, part.units - part.priced)
        return gifts

    def unmarked(self, look):
        return {(e.id, i): collections.Counter() for steps in self.gone_home(look)[1].values() for e, i, _ in steps}

    def hand(self, look, gifts, b, part, name, amount):
        for steps in (b.arrivals, self.gone_home(look)[1][part.by, b.item] if part.by else ()) if amount else ():
            for (e, i, _), some in zip(steps, in_parts(amount, [units for _, _, units in steps])):
                gifts.setdefault((e.id, i), collections.Counter())[name] += some

    @functools.lru_cache(None)
    def favored(self, look):
        rows, gifts = {}, self.gifts(look)
        for e, cell, units, bag, _ in Favoring(self, look, gifts).run() if any(any(bag.values()) for bag in gifts.values()) else []:
            if any(bag.values()):
                way = WAYS.get(of(cell).code, "used")
                key = (list(WAYS.values()).index(way), good(cell.unit)[0], cell.place or e.at["place"], cell.purpose or e.at["purpose"], self.friendly(e, look), e.effective <= look.start)
                bags, trail, parts = rows.setdefault(key, (collections.Counter(), [], []))
                bags.update(bag)
                trail.append((e, units))
                parts.append((e, bag[""]))
        return {key: (bag[""], {name: units for name, units in sorted(bag.items()) if name and units}, trail, parts) for key, (bag, trail, parts) in sorted(rows.items(), key=lambda row: row[0])
                if any(bag.values())}

    def favor(self, look):
        mine = [row for key, row in self.favored(look).items() if not key[4] and not key[5]]
        return sum(row[0] for row in mine), self.unlimited(mine)

    def unlimited(self, rows):
        blind = collections.Counter()
        for row in rows:
            blind.update(row[1])
        return any(units > 0 for units in blind.values())

    def favors(self):
        return [{"way": tuple(WAYS.values())[way], "item": item, "place": word(place), "purpose": word(purpose), "toFriend": aside, "amount": str(amount),
                 "unpriced": [{"item": name, "units": str(units)} for name, units in blind.items()], **followed(trail)}
                for (way, item, place, purpose, aside, early), (amount, blind, trail, _) in self.favored(self.now).items() if not early]

    @functools.lru_cache(None)
    def stays(self, look):
        out = collections.defaultdict(lambda: None)
        self.sales(out, look.during, look)
        return sum(deal.stays for key, deal in out.items() if self.kind_of(key[2]) == "related")

    def above(self, axis, name, kind, ever=False):
        at = {"party": 2, "place": 4, "purpose": 5}[axis]
        return sum(deal.above() for key, deal in (self.ever_sold() if ever else self.trades()).items()
                   if name in self.up(axis, key[at]) and (kind is None or self.kind_of(key[2]) == kind))

    def prices(self, party):
        mine = [deal.prices() for key, deal in self.trades().items() if (key[2] or None) == party]
        return tuple(sum(pair[i] for pair in mine) for i in (0, 1))

    def leaning(self, axis, name, ever=False):
        rows = [row for key, row in self.favored(self.now).items() if name in self.up(axis, key[{"place": 2, "purpose": 3}[axis]]) and (ever or not key[5])]
        if self.unlimited(rows):
            return None
        return self.above(axis, name, "related", ever) + sum(row[0] for row in rows)

    def friends(self):
        rows = {}
        for (way, line, party, item, place, purpose), deal in self.trades().items():
            kind = self.kind_of(party)
            rows.setdefault((KINDS.index(kind), ("sold", "bought", "brought-in").index(way), line, "" if kind == "unknown" else party, item, place, purpose), []).append(deal)
        out = []
        for (kind, way, line, party, item, place, purpose), deals in sorted(rows.items(), key=lambda row: row[0]):
            total = lambda key: sum(getattr(deal, key) for deal in deals)
            trail, goods, priced = both(part for deal in deals for part in deal.trail), CHART[line].line in ("sales", "stock", "plant"), total("priced") != 0
            if trail["count"] != "0":
                gained, lost = (sum(deal.prices()[i] for deal in deals) for i in (0, 1))
                out.append({"kind": KINDS[kind], "way": ("sold", "bought", "brought-in")[way], "party": word(party), "line": CHART[line].line, "item": word(item), "place": word(place),
                            "purpose": word(purpose), "units": big(total("units") if goods else None), "paid": str(total("paid")), "priced": big(total("priced") if goods else None), "elsewhere": big(total("far") if goods and way else None),
                            "compared": big(total("compared") if goods else None), "independent": big(total("independent") if priced else None), "gained": big(gained if priced else None),
                            "lost": big(lost if priced else None), "above": big(None if way else sum(deal.above() for deal in deals)),
                            "cost": big(total("cost") if goods and not way else None), "stays": big(total("stays") if goods and not way else None), **trail})
        return out

    def traded(self, chain):
        sold, bought = collections.defaultdict(collections.Counter), collections.Counter()
        spent, came, filled = collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter)
        posts = [(c, d, other) for e in chain for m in e.moves for (c, d), other in zip(ends(m), (m.b, m.a))]
        ships = {(good(c.unit)[0], c.lot): (good(c.unit)[0], True, c.party, c.place, c.purpose) for c, d, other in posts if of(c).code == "out:sold" and real(c) and c.party and of(other).code == "held:service"}
        for c, d, other in posts:
            code, goods, plant = of(c).code, good(c.unit)[0] if real(c) else c.item, of(other).code == "held:service"
            if c.party and (code == "out:sold" and real(c) or code in ("revenue:goods", "expense:goods")):
                sold[(goods, plant, c.party, c.place, c.purpose)][{"out:sold": "units", "revenue:goods": "price"}.get(code, "cost")] += -d if code == "revenue:goods" else d
            if code == "in:bought" and real(c):
                came[goods, plant] -= d
                bought[(goods, plant, c.party, self.port(self.book.by_id[self.book.starts[chain[0].id]], c.place, other.place))] -= d if c.party else 0
            filling = None
            if of(c).line == "stock" and of(other).code != "expense:goods" and not (of(other).line == "stock" and other.item == c.item):
                filling = c.item, False
            if (of(c).line == "plant" or code == "revenue:gain") and of(other).line != "plant":
                left = ships.get((c.item, c.lot))
                if left:
                    sold[left]["price"] -= 0 if earning(other) else d
                    sold[left]["cost"] -= d if of(c).line == "plant" else 0
                elif of(c).line == "plant" and not earning(other):
                    filling = c.item, True
            if filling:
                spent[filling] += d
                filled[filling][c] += d
        shelves = lambda kind: sorted((c for c, paid in filled[kind].items() if paid > 0), key=sort_key)
        return sold, {key: (units, share(spent[key[:2]], units, came[key[:2]]), shelves(key[:2])) for key, units in bought.items() if units > 0}

    @functools.lru_cache(None)
    def trips(self):
        chains, lanes, out = {}, collections.defaultdict(list), []
        for e in self.book.entries:
            if e.effective is not None and e.admitted is not None and e.admitted <= self.now.known:
                chains.setdefault(self.book.starts[e.id], []).append(e)
        for chain in sorted((c for c in chains.values()), key=self.first_trade):
            first = self.first_trade(chain, whole=True)
            if first is None:
                continue
            sold, bought = self.traded(chain)
            for (*kind, party, place, purpose), sums in sorted(sold.items()):
                lane, station = lanes[(*kind, party)], self.port(self.book.by_id[self.book.starts[first.id]], place)
                if sums["units"] > 0 and first.effective <= self.now.end:
                    lane.append({"sale": first, "station": station, "place": place, "purpose": purpose, "units": sums["units"], "left": sums["units"], "sold": sums["price"], "cost": sums["cost"]})
                if sums["units"] < 0:
                    out += self.met(lane, *kind, party, first, -sums["units"], -sums["price"], station, True)
            for (*kind, party, station), (units, paid, cells) in sorted(bought.items(), key=lambda x: x[0]):
                out += [{**trip, "cells": cells} for trip in self.met(lanes[(*kind, party)], *kind, party, first, units, paid, station)]
        return out

    @functools.lru_cache(None)
    def taken_out(self):
        known, out = {e.id: e for e in self.book.entries if e.effective is not None and e.admitted is not None and e.admitted <= self.now.known}, []
        for link in (e for e in self.now.all if e.corrects):
            for unit in sorted({c.unit for m in link.moves for c in (m.a, m.b) if good(c.unit) and real(c)}):
                item = good(unit)[0]
                sums, parties, plant = collections.Counter(), set(), False
                for m in link.moves:
                    for (c, d), other in zip(ends(m), (m.b, m.a)):
                        code = of(c).code
                        if c.unit == unit and code in ("out:sold", "out:given", "held:away"):
                            sums["gone" if code[:3] == "out" else "away"] += d
                            parties |= {c.party} if code[:3] == "out" else set()
                            plant = plant or of(other).code == "held:service"
                        if c.item == item and c.unit == "cr":
                            asset = of(c).line == "plant" and of(other).line != "plant"
                            sums["sold"] += d * (asset or code in ("revenue:goods", "revenue:gain"))
                            sums["cost"] += d * (asset - (code in ("expense:goods", "expense:aid", "equity:distributed")))
                if sums["away"] <= 0 or sums["gone"] >= 0:
                    continue
                deal = known[self.book.starts[link.id]]
                back = next((known[key] for key in link.evidence if key in known and any(of(m.a).code == "held:away" for m in known[key].moves)), None)
                more = sum(d for m in back.moves for c, d in ends(m) if c.item == item and of(c).code in ("expense:other", "revenue:gain")) if back else 0
                inside = back is not None and self.now.start < back.effective <= self.now.end
                out.append({"early": deal.effective <= self.now.start and not inside, "item": item, "plant": plant, "party": max(parties), "units": sums["away"], "sold": sums["sold"], "cost": sums["cost"],
                            "paid": sums["sold"] + more, "change": 0, "ends": (deal, back) if back else (deal,), "link": link})
        return out

    def first_trade(self, chain, whole=False):
        trades = [e for e in chain if e.touches(lambda c: c.party and of(c).code in ("out:sold", "in:bought"))]
        first = min(trades, key=lambda e: e.key(), default=None)
        return first if whole else (float("inf"),) if first is None else first.key()

    def met(self, lane, item, plant, party, back, units, paid, station, named=False):
        now, done = self.now, 0
        for sale in lane:
            far = station and sale["station"] and station != sale["station"] and self.kind_of(party) in NEAR
            step = 0 if far or not named and back.effective - sale["sale"].effective > self.back else min(sale["left"], units - done)
            if step == 0:
                continue
            used = sale["units"] - sale["left"]
            part = lambda whole, start, size: share(whole, start + step, size) - share(whole, start, size)
            p, c, q = part(sale["sold"], used, sale["units"]), part(sale["cost"], used, sale["units"]), part(paid, done, units)
            sale["left"] -= step
            done += step
            here, inside = sale["sale"].effective > now.start, back.effective <= now.end
            if not (named and inside):
                yield {"early": not here and not (inside and back.effective > now.start), "item": item, "plant": plant, "party": party, "place": sale["place"], "purpose": sale["purpose"], "here": here, "done": inside, "units": step, "sold": p, "cost": c, "paid": q,
                       "worth": c - q if inside else c - p, "change": here * (c - p) + inside * (p - q), "ends": (sale["sale"], back)}

    @functools.lru_cache(None)
    def goods_gone(self):
        trace = Tracing(self, self.now)
        trace.rows = trace.run()
        trace.kept = {cell: bag for cell, (units, bag) in trace.shelf.items() if units > 0 and of(cell).element == "held"}
        return trace

    @functools.lru_cache(None)
    def inputs(self):
        gone = [Gone(e, cell, units, collections.Counter({good(cell.unit)[0]: units}), (e.id, i)) for e in self.now.all for i, cell, units in self.unsupported(e, GONE) if real(cell)]
        return [row for row in gone + self.goods_gone().rows if not (of(row.cell).code == "out:given" and self.kind_of(row.cell.party) in TIED)]


Gone = collections.namedtuple("Gone", "e cell units bag by")


class Tracing:
    unit, ways = "unpriced:", GONE

    def __init__(self, close, look):
        self.close, self.now = close, look
        self.shelf, self.pots, self.gone = {}, collections.defaultdict(list), []
        self.ended, self.fed = {}, set()
        for e in look.all:
            for c in (c for m in e.moves for c in (m.a, m.b) if c.lot):
                if is_contract(c):
                    self.ended[c.lot] = e
                elif of(c).code in MAKES:
                    self.ended.setdefault(c.lot, None)

    def home(self, cell):
        return cell

    def arrived(self, e, index, m):
        return self.missing(good(m.a.unit)[0], m.amount)

    def missing(self, name, units):
        return collections.Counter({name: units})

    def sent_back(self, cell):
        return of(cell).code in MAKES

    def came_with(self, e, index):
        return None

    def turn(self, e):
        self.loose = False
        mine = [m for m in e.moves if m.a.unit.startswith(self.unit)]
        if any(of(m.a).element == "in" and of(m.a).code not in MAKES for m in mine):
            return 0
        return 1 if any(self.pot(m.b) for m in mine) else 2 if any(of(m.a).code in MAKES for m in mine) else 3

    def run(self):
        for _, _, _, e in sorted((e.effective, self.turn(e), i, e) for i, e in enumerate(self.now.all)):
            self.loose = any(of(m.a).code in MAKES and not m.a.lot for m in e.moves)
            self.waiting = {}
            for i, m in enumerate(e.moves):
                if m.a.unit.startswith(self.unit) and self.home(m.a) != self.home(m.b):
                    self.step(e, i, m)
            self.fed.discard("")
            for cell, units, bag, by in self.pots.pop("", []):
                self.leave(e, cell, units, bag, by)
        open_lots = {c.lot for c in self.close.book.cells if is_contract(c) and self.now.last[c]}
        for lot, waits in self.pots.items():
            for cell, units, bag, by in waits if lot not in open_lots else []:
                if units:
                    since, end = self.close.book.by_id[by[0]], self.ended.get(lot)
                    self.leave(max((since, end or since), key=lambda e: e.key()), cell, units, bag, by)
        return self.gone

    def pot(self, cell):
        waits = of(cell).code == "out:spent" or of(cell).code == "out:used" and (cell.lot in self.ended if cell.lot else self.loose)
        return cell.lot if waits else None

    def leave(self, e, cell, units, bag, by):
        self.gone.append(Gone(e, cell, units, bag, by))

    def step(self, e, index, m):
        name, kept = good(m.a.unit)[0], lambda c: of(c).element in ("held", "out")
        if kept(m.a) and self.sent_back(m.b):
            (units, bag), own = self.shelf.get(self.home(m.a), (0, {})), self.came_with(e, index)
            left = collections.Counter(bag)
            left.subtract(own or {})
            self.shelf[self.home(m.a)] = (units - m.amount, left if units > m.amount else {})
            if units <= m.amount and own is not None and any(left.values()):
                self.leave(e, m.b, m.amount, left, (e.id, index))
            return
        source, target = self.pot(m.a), self.pot(m.b)
        if of(m.a).code in MAKES:
            bag = self.poured(e, index, m)
        elif source is not None:
            bag = self.taken_back(source, m, name)
        elif kept(m.a):
            bag = self.taken(self.home(m.a), m.amount, name)
        else:
            bag = self.arrived(e, index, m)
        if source is None and of(m.a).code in self.ways:
            self.leave(e, m.a, -m.amount, collections.Counter({k: -v for k, v in bag.items()}), (e.id, index))
        if target is not None:
            self.fed.add(target)
            self.pots[target].append([m.b, m.amount, bag, (e.id, index)])
            return
        if kept(m.b):
            units, had = self.shelf.get(self.home(m.b), (0, {}))
            total = units + m.amount
            shelf = collections.Counter(had)
            shelf.update({k: signed(v, total, m.amount) for k, v in bag.items()} if total > 0 else {})
            self.shelf[self.home(m.b)] = (total, shelf)
        if of(m.b).code in self.ways:
            self.leave(e, m.b, m.amount, bag, (e.id, index))

    def cut(self, bag, units, whole):
        part = collections.Counter({k: signed(v, units, whole) if units > 0 else 0 for k, v in bag.items()})
        return part, {k: v - part[k] for k, v in bag.items()}

    def taken(self, home, units, name):
        held, bag = self.shelf.get(home, (0, {}))
        ready = min(max(held, 0), units)
        part, rest = self.cut(bag, ready, max(held, 0))
        self.shelf[home] = (held - units, rest)
        part.update(self.missing(name, units - ready))
        return part

    def taken_back(self, lot, m, name):
        out, left = collections.Counter(), m.amount
        for wait in reversed(self.pots[lot]):
            if wait[0] == m.a:
                units = min(left, wait[1])
                part, wait[2] = self.cut(wait[2], units, wait[1])
                out.update(part)
                wait[1] -= units
                left -= units
        out.update(self.missing(name, left))
        return out

    def poured(self, e, index, m):
        lot = m.a.lot
        if lot not in self.fed:
            return self.missing(good(m.a.unit)[0], m.amount)
        whole = collections.Counter()
        for _, _, bag, _ in self.pots.pop(lot, []):
            whole.update(bag)
        outs = [(i, x) for i, x in enumerate(e.moves) if i >= index and x.a.unit.startswith(self.unit) and of(x.a).code in MAKES and x.a.lot == lot]
        value = lambda name: sum(x.amount for x in e.moves if self.valued(x.b, name) and not self.valued(x.a, name))
        weights = [value(good(x.a.unit)[0]) for _, x in outs]
        weights = weights if all(weights) else [x.amount for _, x in outs]
        for name, units in whole.items():
            for (i, _), part in zip(outs, divided(units, weights)):
                self.waiting.setdefault(i, collections.Counter())[name] += part
        return self.waiting.pop(index, collections.Counter())

    def valued(self, cell, name):
        return of(cell).line in ("stock", "plant") and cell.item == name


class Favoring(Tracing):
    unit, ways = "item:", LEAVES

    def __init__(self, close, look, gifts):
        super().__init__(close, look)
        self.gifts = gifts

    def home(self, cell):
        if of(cell).element != "held":
            return cell
        busy = of(cell).code if of(cell).code in ("held:service", "held:job") else ""
        return cell.unit, "" if self.close.wide and not cell.lot and busy != "held:service" else cell.place, cell.lot, busy

    def arrived(self, e, index, m):
        return collections.Counter(self.gifts.get((e.id, index), {}))

    def missing(self, name, units):
        return collections.Counter()

    def sent_back(self, cell):
        return super().sent_back(cell) or of(cell).element == "in"

    def came_with(self, e, index):
        return self.gifts.get((e.id, index))

    def run(self):
        return [row for row in super().run() if not (of(row[1]).code == "out:given" and self.close.kind_of(row[1].party) in TIED)]
