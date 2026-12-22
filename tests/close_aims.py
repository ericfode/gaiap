"""The second close on the verdict of a purpose: what it sold, used, passed on and still holds"""

import collections
import functools

from close_deals import THINGS, sent
from close_origins import Pot
from close_reference import ends, good, is_contract, of, real

MONTH = 30 * 86_400_000
SELLS = ("revenue:goods", "revenue:service", "revenue:interest")
WORKS = ("memo:open:job", "memo:open:run", "memo:open:build", "memo:open:parcel")
Part = collections.namedtuple("Part", "low high fewer more stuck wakes loud counted", defaults=(0, 0, 0, 0, 0, None, True, True))


def below(account, name):
    return account == name or account.startswith(name + ":")


def added(a, b):
    return None if a is None or b is None else a + b


class Aim:
    def __init__(self, **told):
        self.told = told
        self.__dict__.update(told)

    def word(self, result, side, parts, spare=0):
        sold, cost, holds, awake, worked = self.sales, self.cost, self.holds, self.happened, self.worked
        for part in parts:
            shift = part.low if side == "low" else part.high
            if side == "low":
                holds, worked = holds - part.stuck, worked or part.wakes == "hours"
                awake = awake or part.loud and (shift != 0 or bool(part.wakes))
            else:
                awake = awake or part.loud and (shift is None or shift > 0 or part.more > 0 or bool(part.wakes))
            if not part.counted:
                continue
            result = added(result, shift)
            if side == "low":
                sold, cost = sold - part.fewer, None if cost is None or shift is None else cost + max(0, -shift - part.fewer)
            else:
                sold, cost = sold + part.more, None if cost is None else cost - max(0, (shift or 0) - part.more)
        if side == "low" and spare and cost is not None:
            result, cost = result + spare, max(self.cost, cost - spare)
        covered = result is not None and result >= 0 or side == "high" and result is None
        if not awake:
            return "quiet"
        if sold > 0:
            return "yes" if covered else "unfinished" if self.runs and result is not None and self.closes(holds, -result) else "no"
        if self.feeds and sold == 0 and cost == 0:
            return "feeds"
        if self.runs and (holds > 0 or cost == 0):
            return "unfinished"
        return "no" if worked or cost != 0 or not covered else "quiet"

    def closes(self, holds, short):
        margin = self.goodsSales - self.goodsCost
        return holds > 0 and (self.goodsSales == 0 or margin > 0 and margin * holds >= short * self.goodsCost)

    def show(self):
        return {key: value if isinstance(value, bool) or value is None else str(value) for key, value in self.told.items()}


class Passing:
    def __init__(self, close, look):
        self.close, self.look, self.origin = close, look, close.origin(look)
        self.gave, self.ended, self.sent = collections.Counter(self.origin.gave), set(self.origin.ended), set()
        self.brought, self.pots, self.left = collections.defaultdict(collections.Counter), collections.defaultdict(Pot), collections.defaultdict(set)
        self.stood, self.took = collections.defaultdict(Pot), {}
        self.works = {c.lot for c in close.book.cells if any(below(c.account, name) for name in WORKS) and look.last[c] > 0}
        for e in sorted(look.all, key=lambda e: (e.effective, self.turn(e))):
            for i, m in enumerate(e.moves):
                if self.home(m.a) or self.home(m.b) or self.outside(m.a) and self.outside(m.b):
                    self.follow(e, i, m)

    def outside(self, c):
        return of(c).element == "out" and bool(good(c.unit))

    def rest(self, cells):
        out = Pot()
        for home in dict.fromkeys(map(self.home, cells)):
            for owner, part in self.pots[home].parts.items() if home else ():
                out.add(owner, part)
        return out.parts

    def home(self, c):
        code = of(c).code
        if of(c).element != "held" or code == "held:custody" or not good(c.unit):
            return None
        busy = code if code in ("held:service", "held:job") else ""
        return c.unit, "" if c.lot or self.close.wide and busy != "held:service" else c.place, c.lot, busy

    def turn(self, e):
        if e.corrects:
            return 4
        moves = [m for m in e.moves if self.home(m.a) or self.home(m.b)]
        into = [m for m in moves if of(m.b).code == "held:job"]
        out = [m for m in moves if of(m.a).code == "held:job" and m not in into]
        fresh = [m for m in moves if m not in into and m not in out and not self.home(m.a) and of(m.a).code != "in:made"]
        return 0 if fresh else 1 if into else 2 if out else 3

    def rack(self, c):
        return (c.place, c.unit) if self.home(c) and of(c).code in ("held:free", "held:reserved") and c.place and real(c) else None

    def arrives(self, m):
        stands = lambda c: self.home(c) and of(c).code not in ("held:service", "held:job")
        rides = lambda c: of(c).code in ("held:transit", "held:away")
        if not stands(m.a) or rides(m.a) and m.a.lot in self.close.book.by_id:
            return False
        if rides(m.b) and not rides(m.a) and m.a.place:
            self.left[m.b.unit, m.b.lot].add(m.a.place)
        if not stands(m.b) or rides(m.b) or not m.b.place:
            return False
        starts = self.left.get((m.a.unit, m.a.lot)) if rides(m.a) else None
        return any(place != m.b.place for place in starts) if starts else m.a.place != m.b.place

    def follow(self, e, i, m):
        during, own, lot_owner = e in self.look.during, self.origin.named(e, m), self.origin.owners
        if own and self.rack(m.a) != self.rack(m.b):
            for spot, sign in ((self.rack(m.a), -1), (self.rack(m.b), 1)):
                if spot:
                    self.brought[own][spot] += sign * m.amount
        if self.arrives(m) and own and m.b.lot not in self.works:
            self.sent.add((own, during))
        a, b = self.home(m.a), self.home(m.b)
        if a and a == b:
            return
        who = own or next((lot_owner[lot] for lot in (m.b.lot, m.a.lot, e.at["lot"]) if lot in lot_owner), "")
        if self.outside(m.a):
            known, out = min(m.amount, sum(self.stood[m.a].parts.values())), Pot()
            for owner, part in [*self.stood[m.a].take(known).items(), (who, m.amount - known)]:
                out.add(owner, part)
            parts = out.parts
        elif a:
            first = min(self.pots[a].parts.get(own, 0), m.amount) if of(m.b).element == "in" else 0
            out = Pot()
            out.add(own, first)
            self.pots[a].add(own, -first)
            for owner, part in self.pots[a].take(m.amount - first).items():
                out.add(owner, part)
            parts = out.parts
        else:
            parts = {who: m.amount}
        codes = [of(c).code for c in (m.a, m.b)]
        if (self.outside(m.a) or self.outside(m.b)) and (not own or "out:lost" in codes or "out:missing" in codes):
            self.took[e.id, i] = dict(parts)
        if self.outside(m.b):
            for owner, part in parts.items():
                self.stood[m.b].add(owner, part)
        if self.outside(m.b) and a:
            self.ended |= {owner for owner, part in parts.items() if owner and part > 0 and during}
            if codes[1] not in ("out:lost", "out:missing"):
                self.pass_on(parts, who, during, 1, m.a.unit)
        if not b:
            return
        if self.outside(m.a) and codes[0] not in ("out:lost", "out:missing"):
            self.pass_on(parts, who, during, -1, m.a.unit)
        keeper = lot_owner.get(m.b.lot, "") if b[3] else ""
        if keeper:
            self.pass_on(parts, keeper, during, 1, m.a.unit)
        for owner, part in ({keeper: m.amount} if keeper else parts).items():
            self.pots[b].add(owner, part)

    def pass_on(self, parts, taker, during, sign, unit):
        self.gave.update({(owner, taker, during, unit): sign * part for owner, part in parts.items() if owner and part > 0 and owner != taker})


class Aiming:
    @functools.lru_cache(None)
    def passing(self, look):
        return Passing(self, look)

    @functools.lru_cache(None)
    def ship_sales(self):
        out = collections.defaultdict(lambda: [0, 0])
        for start in self.chains:
            links = self.booked(start)
            handed = [m.b if of(m.b).code == "out:sold" else m.a for e in links for m in e.moves if {of(m.a).code, of(m.b).code} == {"held:service", "out:sold"}]
            names = {("lot", c.lot) if c.lot else ("item", good(c.unit)[0]) for c in handed if real(c)}
            for e in links if names else ():
                for i, m in enumerate(e.moves):
                    for (c, d), other in zip(ends(m), (m.b, m.a)):
                        plant = of(c).line == "plant"
                        if (plant or of(c).code == "revenue:gain") and of(other).line != "plant" and (("lot", c.lot) if c.lot else ("item", c.item)) in names:
                            out[e.id, i][0] -= 0 if of(other).element in ("revenue", "expense") else d
                            out[e.id, i][1] -= d if plant else 0
        return out

    @functools.lru_cache(None)
    def gains_and_rights(self):
        fro, rights, bought = collections.Counter(), collections.Counter(), {}
        settles = lambda c: c.unit == "cr" and of(c).element in ("asset", "liability", "equity") and of(c).line not in THINGS
        for start in sorted(self.chains, key=lambda start: self.book.by_id[start].key()):
            sides = [(e, i, c, d, other) for e in self.booked(start) for i, m in enumerate(e.moves) for (c, d), other in zip(ends(m), (m.b, m.a)) if settles(other)]
            left, home = collections.Counter(), sent(self.booked(start))
            for _, _, c, d, _ in sides:
                left[c.lot] += d if of(c).code == "asset:right" else 0
            for e, i, c, d, other in sides:
                time, giver = bought.get(c.lot, (0, ""))
                returned = bool(giver) and giver == e.at["party"] and e.effective - time <= self.idle
                if of(c).code == "asset:right" and c.lot and left[c.lot] < 0 and not returned:
                    rights[e.id, i] -= d
                if of(c).code == "revenue:gain":
                    right = c.lot in bought and not c.item
                    if of(other).code == "liability:borrowed" or c.item in home or right and returned:
                        fro[e.id, i] -= d
                    elif right:
                        rights[e.id, i] -= d
            for e in self.booked(start)[:1]:
                for m in e.moves:
                    if of(m.b).code == "asset:right" and m.b.lot:
                        bought.setdefault(m.b.lot, (e.effective, m.b.party))
        return fro, rights

    def sold_in(self, e, i):
        m, others = e.moves[i], [self.ship_sales().get((e.id, i), [0])[0], *(rows[e.id, i] for rows in self.gains_and_rights())]
        yield from ((c.purpose, -d) for c, d in ends(m) if of(c).code in SELLS)
        if any(others):
            yield m.b.purpose or m.a.purpose or e.at["purpose"], sum(others)

    def sales_of(self, e, wanted=lambda e, m: True, during=None):
        out, during = collections.Counter(), (e in self.now.loose or e.effective > self.now.start) if during is None else during
        for i, m in enumerate(e.moves):
            for purpose, price in self.sold_in(e, i) if wanted(e, m) else ():
                for name in self.up("purpose", purpose):
                    if name and (during or self.lives(name)):
                        out[f"pays:purpose:{name}"] += price
        return {v: price for v, price in out.items() if v in self.board and price}

    def went(self, name, whole):
        passes, mine = self.passing(self.now), lambda owner: name in self.up("purpose", owner)
        return any((whole or during) and mine(owner) and not mine(taker) for (owner, taker, during, _), left in passes.gave.items() if left > 0) or any((whole or during) and mine(owner) for owner, during in passes.sent)

    def stirred(self, name):
        passes, mine = self.passing(self.now), lambda owner: name in self.up("purpose", owner)
        return any(map(mine, passes.ended)) or any(during and mine(owner) for owner, during in passes.sent)

    def holdings(self, name):
        now, mine = self.now, lambda owner: bool(owner) and name in self.up("purpose", owner)
        stock = sum(part for home, pot in self.origin(now).pots.items() if home[0] in ("stock", "work-in-progress") for owner, part in pot.parts.items() if mine(owner))
        lots, still_open = {}, {c.lot for c in self.book.cells if is_contract(c) and now.last[c] > 0}
        for c in self.book.cells:
            if is_contract(c) and c.purpose and c.lot in still_open - {""}:
                lots[c.lot] = min(lots.get(c.lot, c.purpose), c.purpose)
        aside = self.set_aside(now)
        errands = sum(now.last[c] if of(c).line in ("stock", "work-in-progress") else aside.get(c, 0) for c in self.book.cells if mine(lots.get(c.lot, "")))
        nets = collections.Counter()
        for owner, net in self.passing(now).brought.items():
            if mine(owner):
                nets.update(net)
        lies = collections.Counter()
        for c in self.book.cells:
            if self.passing(now).rack(c):
                lies[c.place, c.unit] += now.last[c]
        shelf = sum(self.cost_of(good(unit)[0], place, "", min(units, lies[place, unit])) for (place, unit), units in nets.items() if min(units, lies[place, unit]) > 0)
        return max(stock, errands, shelf, 0)

    def runs(self, name):
        known = next(p for p in self.listed("purpose") if p["id"] == name)
        rule, began = self.in_force(known), self.first_entry(name)
        return known["level"] in ("order", "project") and not (rule and rule["status"] == "closed") and (began is None or began + MONTH >= self.now.end)

    @functools.lru_cache(None)
    def first_entry(self, name):
        about = lambda purpose: purpose and name in self.up("purpose", purpose)
        return next((e.effective for e in self.now.all if about(e.at["purpose"]) or e.touches(lambda c: about(c.purpose))), None)

    @functools.lru_cache(None)
    def aim_of(self, name):
        known = next((p for p in self.listed("purpose") if p["id"] == name), None)
        if known is None or known["aim"] != "earn":
            return None
        now, whole, about = self.now, self.lives(name), lambda purpose: name in self.up("purpose", purpose)
        part = next(p for p in self.parts("purpose") if p["id"] == name)
        entries, turn = now.all if whole else now.during, lambda c: now.last[c] if whole else now.turn(c)
        ships = [self.ship_sales()[e.id, i] for e in entries for i, m in enumerate(e.moves) if (e.id, i) in self.ship_sales() and about(m.b.purpose or m.a.purpose or e.at["purpose"])]
        total = lambda *codes: sum(turn(c) for c in part["under"] if of(c).code in codes)
        hours = any(turn(c) for c in part["under"] if of(c).element == "time" and of(c).code not in ("time:idle", "time:offline", "time:available"))
        blank = sum(row.units for row in self.inputs() if of(row.cell).code != "out:missing" and about(row.cell.purpose or row.e.at["purpose"]) and (whole or row.e in now.during))
        price, worth = sum(x[0] for x in ships), sum(x[1] for x in ships)
        fro, rights = (sum(rows[e.id, i] for e in entries for i, m in enumerate(e.moves) if rows[e.id, i] and about(m.b.purpose or m.a.purpose or e.at["purpose"])) for rows in self.gains_and_rights())
        timed, began = known["level"] in ("order", "project"), self.first_entry(name)
        sums = self.whole_life(name, part["under"], part["own"]) if whole else part
        return Aim(happened=self.active(name), runs=self.runs(name), endsMs=began + MONTH if timed and began is not None else None,
                   feeds=all(int(goal["amount"]) == 0 for goal in known["goals"]) and self.went(name, whole), worked=hours or blank != 0, cost=sums["cost"], sales=price + fro + rights - total(*SELLS),
                   goodsSales=price - total("revenue:goods"), goodsCost=worth + total("expense:goods"), returnGains=fro, rightsSales=rights, holds=self.holdings(name),
                   fromFriends=self.above("purpose", name, "related", whole))
