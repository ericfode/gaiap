"""The second close on deals with friends and strangers, and on what came in without a price"""

import collections
import functools
import itertools

from close_reference import CHART, LEAVES, ends, followed, good, head, head_of, of, real, share, word

SALES = ("revenue:goods", "revenue:service", "revenue:interest")
MAKES = ("in:made", "in:mined", "in:salvaged", "in:looted")


def divided(amount, weights):
    marks = [amount * upto // sum(weights) for upto in itertools.accumulate(weights)]
    return [b - a for a, b in zip([0, *marks], marks)]


class Friend:
    def __init__(self):
        self.units = self.priced = self.independent = self.paid = self.over = 0
        self.trail = []

    def above(self):
        return max(0, min(self.paid, max(self.over, self.paid - self.independent)))


class Deals:
    def tied(self, cell):
        return of(cell).code in SALES and self.dealing(cell) in ("related", "unknown")

    @functools.lru_cache(None)
    def friendly_sales(self):
        now, out, left, done = self.now, {}, {}, set()
        for e in now.during:
            start = self.book.starts[e.id]
            if start in done or not e.touches(self.tied):
                continue
            done.add(start)
            pieces = {}
            parts = [(x, c, d) for x in self.deals(now)[start] if x.effective > now.start for m in x.moves for c, d in ends(m)]
            for x, c, d in parts:
                if self.tied(c):
                    key = (head(c), c.party, c.item, c.place, c.purpose)
                    out.setdefault(key, Friend()).trail.append((x, -d))
                    pieces.setdefault(key, [0, 0])[0] -= d
            for x, c, d in parts:
                key = (head_of("sales", "revenue"), c.party, good(c.unit)[0], c.place, c.purpose) if of(c).code == "out:sold" and real(c) else None
                if key in pieces:
                    pieces[key][1] += d
            for key in sorted(pieces):
                self.settle(out[key], *pieces[key], key[2], key[3], e.effective, left)
        return out

    def settle(self, deal, paid, units, item, place, time, left):
        deal.paid += paid
        if units > 0:
            rest, fair = units, 0
            for at, q in self.bids_near(item, place, time):
                part = min(left.setdefault(at, int(q["depth"])), rest)
                left[at] -= part
                rest -= part
                fair += part * int(q["price"])
            deal.units, deal.priced, deal.independent = deal.units + units, deal.priced + units - rest, deal.independent + fair
            deal.over += max(0, paid - fair)
            return
        back = min(-units, deal.units)
        deal.priced, deal.independent, deal.over = (v - share(v, back, deal.units) for v in (deal.priced, deal.independent, deal.over))
        deal.units -= back
        if units == 0 or paid > 0:
            deal.over = max(0, deal.over + paid)

    def bids_near(self, item, place, time):
        seen = [(i, q) for i, q in enumerate(self.p.get("quotes", []))
                if q["side"] == "bid" and (q["item"], q["place"]) == (item, place) and int(q.get("depth") or 0) and int(q["atMs"]) <= self.now.known]
        near = min((int(q["atMs"]) for _, q in seen), key=lambda at: (abs(at - time), at), default=None)
        if near is None or abs(near - time) > self.fresh:
            return []
        return sorted(((i, q) for i, q in seen if int(q["atMs"]) == near), key=lambda x: (-int(x[1]["price"]), x[0]))

    def above(self, axis, name, kind):
        at = {"party": 1, "place": 3, "purpose": 4}[axis]
        return sum(deal.above() for key, deal in self.friendly_sales().items() if name in self.up(axis, key[at]) and (kind is None or self.kinds.get(key[1], "unknown") == kind))

    def friends(self):
        rows = {}
        for (line, party, item, place, purpose), deal in self.friendly_sales().items():
            kind = self.kinds.get(party, "unknown")
            rows.setdefault((kind == "unknown", line, "" if kind == "unknown" else party, item, place, purpose), []).append(deal)
        out = []
        for (strange, line, party, item, place, purpose), deals in sorted(rows.items(), key=lambda row: row[0]):
            total = lambda key: sum(getattr(deal, key) for deal in deals)
            trail = followed(part for deal in deals for part in deal.trail)
            goods = lambda key: str(total(key)) if CHART[line].line == "sales" else None
            if trail["count"] != "0":
                out.append({"kind": "unknown" if strange else "related", "party": word(party), "line": CHART[line].line, "item": word(item), "place": word(place), "purpose": word(purpose),
                            "units": goods("units"), "priced": goods("priced"), "paid": str(total("paid")), "independent": str(total("independent")) if total("priced") else None,
                            "above": str(sum(deal.above() for deal in deals)), **trail})
        return out

    def traded(self, chain):
        sold, bought = collections.defaultdict(collections.Counter), collections.Counter()
        spent, came = collections.Counter(), collections.Counter()
        for m in (m for e in chain for m in e.moves):
            for (c, d), other in zip(ends(m), (m.b, m.a)):
                code, goods = of(c).code, good(c.unit)[0] if real(c) else c.item
                if c.party and (code == "out:sold" and real(c) or code in ("revenue:goods", "expense:goods")):
                    sold[(goods, c.party, c.place, c.purpose)][code] += d
                if code == "in:bought" and real(c):
                    came[goods] -= d
                    bought[(goods, c.party)] -= d if c.party else 0
                if of(c).line == "stock" and of(other).code != "expense:goods" and not (of(other).line == "stock" and other.item == c.item):
                    spent[c.item] += d
        return sold, {key: (units, share(spent[key[0]], units, came[key[0]])) for key, units in bought.items() if units > 0}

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
            for (item, party, place, purpose), sums in sorted(sold.items()):
                units, paid, cost = sums["out:sold"], -sums["revenue:goods"], sums["expense:goods"]
                if units > 0 and first.effective <= self.now.end:
                    lanes[item, party].append({"sale": first, "place": place, "purpose": purpose, "units": units, "left": units, "sold": paid, "cost": cost})
                if units < 0:
                    out += self.met(lanes[item, party], item, party, first, -units, -paid, True)
            for (item, party), (units, paid) in sorted(bought.items()):
                out += self.met(lanes[item, party], item, party, first, units, paid, False)
        return out

    def first_trade(self, chain, whole=False):
        trades = [e for e in chain if e.touches(lambda c: c.party and of(c).code in ("out:sold", "in:bought"))]
        first = min(trades, key=lambda e: e.key(), default=None)
        return first if whole else (float("inf"),) if first is None else first.key()

    def met(self, lane, item, party, back, units, paid, named):
        now, done = self.now, 0
        for sale in lane:
            step = 0 if not named and back.effective - sale["sale"].effective > self.idle else min(sale["left"], units - done)
            if step == 0:
                continue
            used = sale["units"] - sale["left"]
            part = lambda whole, start, size: share(whole, start + step, size) - share(whole, start, size)
            p, c, q = part(sale["sold"], used, sale["units"]), part(sale["cost"], used, sale["units"]), part(paid, done, units)
            sale["left"] -= step
            done += step
            here, inside = sale["sale"].effective > now.start, back.effective <= now.end
            if not (named and inside) and (here or inside and back.effective > now.start):
                yield {"item": item, "party": party, "place": sale["place"], "purpose": sale["purpose"], "here": here, "done": inside, "units": step, "sold": p, "cost": c, "paid": q,
                       "worth": c - q if inside else c - p, "change": here * (c - p) + inside * (p - q), "ends": (sale["sale"], back)}

    @functools.lru_cache(None)
    def inputs(self):
        gone = [(e, cell, units, collections.Counter({good(cell.unit)[0]: units})) for e in self.now.during for cell, units in self.unsupported(e) if real(cell)]
        return gone + Tracing(self).run()


class Tracing:
    def __init__(self, close):
        self.close, self.now = close, close.now
        self.shelf, self.pots, self.gone = {}, collections.defaultdict(list), []
        self.ended, self.fed = {}, set()
        for e in self.now.all:
            for c in (c for m in e.moves for c in (m.a, m.b) if c.lot):
                if of(c).code == "memo:open":
                    self.ended[c.lot] = e
                elif of(c).code in MAKES:
                    self.ended.setdefault(c.lot, None)

    def run(self):
        for e in self.now.all:
            self.loose = any(of(m.a).code in MAKES and not m.a.lot for m in e.moves)
            self.waiting = {}
            for i, m in enumerate(e.moves):
                if m.a.unit.startswith("unpriced:"):
                    self.step(e, i, m)
            self.fed.discard("")
            for cell, units, bag, _ in self.pots.pop("", []):
                self.leave(e, cell, units, bag)
        open_lots = {c.lot for c in self.close.book.cells if of(c).code == "memo:open" and self.now.last[c]}
        for lot, waits in self.pots.items():
            for cell, units, bag, since in waits if lot not in open_lots else []:
                if units:
                    end = self.ended.get(lot)
                    self.leave(max((since, end or since), key=lambda e: e.key()), cell, units, bag)
        return self.gone

    def pot(self, cell):
        waits = of(cell).code == "out:spent" or of(cell).code == "out:used" and (cell.lot in self.ended if cell.lot else self.loose)
        return cell.lot if waits else None

    def leave(self, e, cell, units, bag):
        if e.effective > self.now.start:
            self.gone.append((e, cell, units, bag))

    def step(self, e, index, m):
        name, kept = good(m.a.unit)[0], lambda c: of(c).element in ("held", "out")
        if kept(m.a) and of(m.b).code in MAKES:
            units, bag = self.shelf.get(m.a, (0, {}))
            self.shelf[m.a] = (units - m.amount, bag if units > m.amount else {})
            return
        source, target = self.pot(m.a), self.pot(m.b)
        if of(m.a).code in MAKES:
            bag = self.poured(e, index, m)
        elif source is not None:
            bag = self.taken_back(source, m, name)
        elif kept(m.a):
            bag = self.taken(m.a, m.amount, name)
        else:
            bag = collections.Counter({name: m.amount})
        if source is None and of(m.a).code in LEAVES:
            self.leave(e, m.a, -m.amount, collections.Counter({k: -v for k, v in bag.items()}))
        if target is not None:
            self.fed.add(target)
            self.pots[target].append([m.b, m.amount, bag, e])
            return
        if kept(m.b):
            units, had = self.shelf.get(m.b, (0, {}))
            total = units + m.amount
            arrived = {k: share(v, total, m.amount) for k, v in bag.items()} if total > 0 else {}
            self.shelf[m.b] = (total, collections.Counter(had) + collections.Counter(arrived))
        if of(m.b).code in LEAVES:
            self.leave(e, m.b, m.amount, bag)

    def cut(self, bag, units, whole):
        part = collections.Counter({k: share(v, units, whole) for k, v in bag.items()})
        return part, {k: v - part[k] for k, v in bag.items()}

    def taken(self, cell, units, name):
        held, bag = self.shelf.get(cell, (0, {}))
        ready = min(max(held, 0), units)
        part, rest = self.cut(bag, ready, max(held, 0))
        self.shelf[cell] = (held - units, rest)
        part[name] += units - ready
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
        out[name] += left
        return out

    def poured(self, e, index, m):
        lot = m.a.lot
        if lot not in self.fed:
            return collections.Counter({good(m.a.unit)[0]: m.amount})
        whole = collections.Counter()
        for _, _, bag, _ in self.pots.pop(lot, []):
            whole.update(bag)
        outs = [(i, x) for i, x in enumerate(e.moves) if i >= index and x.a.unit.startswith("unpriced:") and of(x.a).code in MAKES and x.a.lot == lot]
        value = lambda name: sum(x.amount for x in e.moves if self.valued(x.b, name) and not self.valued(x.a, name))
        weights = [value(good(x.a.unit)[0]) for _, x in outs]
        weights = weights if all(weights) else [x.amount for _, x in outs]
        for name, units in whole.items():
            for (i, _), part in zip(outs, divided(units, weights)):
                self.waiting.setdefault(i, collections.Counter())[name] += part
        return self.waiting.pop(index, collections.Counter())

    def valued(self, cell, name):
        return of(cell).line in ("stock", "plant") and cell.item == name
