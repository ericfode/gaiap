"""Tells what every fact did as gaiap events, one fact after the other, with a small shadow of the books."""
import collections

from export import CANCEL, DAY, OLDER, REFITTED, SCRAPPED, TREASURY, WALLET, Fact
from fleet import Fleet, deaths
from late import Recall
from pairs import CREDIT, NOBODY, Ending, Gap, Lot, Offer, Pair, Plant, add, cell, line, met, nearest, pairs, shares
from rows import about, centi, need
from said import MARKET, TICK, Hearing
from scene import FEE, Scene
from trips import Trips

FUELED = "fuel from another ship"
FACTION = "treasury"
MIXED = "one reading shows several trades, and their messages do not explain what moved"
OLD_OFFER = "the price of an offer from before the books changed, and nobody knows whose offer it is"
TRADED = {"market_sale", "market_purchase", "cogs_volume", "purchase_volume"}
Trade = collections.namedtuple("Trade", "fact side who named offer goods cash spots")


class Story(Hearing, Recall):
    def __init__(self, export, now):
        self.export, self.now = export, now
        self.events, self.lots, self.jobs, self.gaps = {}, {}, collections.OrderedDict(), []
        self.free, self.ahead, self.marks, self.notes, self.renamed = (collections.Counter() for _ in range(5))
        self.gifts, self.travels, self.doubted, self.counted, self.ended = collections.defaultdict(list), [], {}, set(), {}
        self.heard, self.hears, self.delivered, self.rests = collections.Counter(), 0, collections.Counter(), collections.defaultdict(list)
        self.bids, self.veiled, self.nameless = collections.defaultdict(collections.OrderedDict), collections.Counter(), set()
        self.revoked, self.unpaid, self.news, self.levied, self.covers = {}, collections.defaultdict(list), collections.defaultdict(list), collections.Counter(), {}
        self.fleet = Fleet(self)
        self.facts = sorted(export.facts.values(), key=Fact.order)
        self.pairs, self.deaths = {}, deaths(self.facts)
        for fact in self.facts:
            for order in fact.touched | {fill.order for fill in fact.fills}:
                self.news[order].append(fact)
        for fact in self.facts:
            legs = [leg for known, leg in fact.legs if known is None or known <= now]
            rows = pairs(export.register, fact, legs, self.marks)
            if fact.id.startswith("late:"):
                rows = [part for pair in rows for part in self.unproven(fact, pair)]
            with about(fact.id):
                self.pairs[fact.id] = rows if fact.unread else self.accepted(fact, self.dealt(fact, rows))
        self.hear()
        self.recall()
        self.open()
        self.crossed()
        self.between()
        self.one_sided()
        self.trips = Trips(self)
        looks = collections.deque(export.looks)
        for fact in self.facts:
            while looks and looks[0].at < fact.at:
                self.count(looks.popleft())
            self.trips.land(fact, False)
            for where, unit, amount, received, payer, deal in self.gifts[fact.id]:
                self.hears = received
                if tax := self.taxed(payer, where, -amount, deal):
                    self.shift(where, unit, -tax)
                    owner = {"actor": self.export.pilots.get(where.lot.split(":")[1])}
                    self.put(fact, "tax", "spend", {"by": [{"as": "escrow", "lot": where.lot, "amount": str(tax)}], "into": [{"as": "fee:market"}]}, owner, known=received)
                self.shift(where, unit, amount)
            self.hears = max(one.received for one in (fact, *self.rests[fact.id]))
            with about(fact.id):
                self.tell(fact)
            self.trips.land(fact, True)
        for look in looks:
            self.count(look)
        self.fleet.expire(export.end)

    def put(self, fact, slot, kind, data, at=None, rests=(), effective=None, observed=None, known=0):
        id, number, rests = f"{fact.id}/{slot}", 2, (*rests, *self.rests[fact.id])
        while id in self.events:
            id, number = f"{fact.id}/{slot}/{number}", number + 1
        evidence = sorted({one.evidence for one in (fact, *rests) if one.evidence})
        self.events[id] = {
            "kind": kind, "effectiveMs": fact.at if effective is None else effective,
            "observedMs": (fact.seen_at if observed is None else observed) if evidence else None, "evidence": evidence,
            "at": {key: value for key, value in (at or {}).items() if value is not None}, "data": data,
            "known": max(known, *(one.received for one in (fact, *rests)))}
        return id

    def wallet(self, fact):
        return self.at(f"{WALLET}{fact.pilot}", "cr", fact, fact.pilot)

    def nobody(self, fact, unit):
        return self.at(NOBODY if unit == "cr" else f"{NOBODY}:{unit[5:]}", unit, fact, fact.pilot)

    def at(self, account, unit, fact, pilot):
        return cell(self.export.register, fact, {"account_id": account, "unit": unit, "pilot_id": pilot, "base_id": fact.place, "amount": 1})

    def purse(self, fact, pair):
        pilot, item = pair.pilot or fact.pilot, pair.unit[5:]
        if pair.unit == "cr":
            account = f"{WALLET}{pilot}" if pilot else TREASURY
        else:
            account = f"stock:pilot_cargo:{pilot}:{item}" if pilot else f"stock:lockbox:{pair.base or fact.place}:{item}"
        return self.at(account, pair.unit, fact, pilot)

    def shift(self, where, unit, amount):
        if where.role in ("escrow", "goods") and where.lot:
            self.lots[where.lot].holds[unit] += amount
        elif where.role in ("cash", "goods"):
            self.free[where.place, unit] += amount
            self.heard[where.place] = max(self.heard[where.place], self.hears)

    def early(self, where, unit, amount):
        self.ahead[where.key, unit] += amount

    def offer(self, lot, order, worth, tax):
        old = self.bids[lot].get(order, Offer(0, 0))
        self.bids[lot][order] = Offer(old.waits[0] + worth, old.waits[1] + tax, old)

    def asked(self, lot, fact):
        return [(order, old, new, self.bids[lot][order]) for order, old, new in fact.repriced() if order in self.bids[lot]]

    def reprice(self, lot, fact, put):
        rows = self.asked(lot, fact)
        loose = sum(CREDIT * (offer.fills + 1) * (old + new) // old for _, old, new, offer in rows)
        gone = next((units for units in self.unheard(fact, rows, put) if abs(put - sum(map(sum, self.moved(rows, units)))) <= loose), None)
        if gone is None:
            return None
        moves, missing = self.moved(rows, gone), {}
        moves[-1][1] += put - sum(map(sum, moves))
        for (order, old, _, offer), units, (worth, tax) in zip(rows, gone, moves):
            if units:
                missing[order] = Offer(units * old, offer.fill(units * old))
            self.offer(lot, order, worth, tax)
        return sum(tax for _, tax in moves), missing

    @staticmethod
    def moved(rows, gone):
        moves = []
        for (_, old, new, offer), units in zip(rows, gone):
            worth, tax = offer.waits
            rest = worth - units * old, tax - nearest(tax, units * old, worth or 1)
            moves.append([rest[0] * new // old - rest[0], nearest(rest[1], new, old) - rest[1]])
        return moves

    def new_prices(self, fact, told):
        till, lot, rows = self.at(TREASURY, "cr", fact, None), self.at("asset:escrow:faction", "cr", fact, None), []
        till.early = True
        if not told and {order for order, _, _ in fact.repriced()} - self.export.faction_orders and self.spare(fact, lot, "cr") > 0:
            self.notes[OLD_OFFER] += 1
        for order, old, new, offer in self.asked(lot.lot, fact):
            rows.append((order, old, new, Offer(*offer.waits)))
            for fill in fact.fills:
                if fill.order == order and fact.before(fill):
                    rows[-1][3].fill(fill.worth)
        puts, fee = [sum(one) for one in self.moved(rows, self.announced(fact, rows))], self.fees(fact, told)[1] * fact.done
        self.veiled[lot.key, "cr"] += sum(puts)
        for amount, source, sink in *((put, till, lot) for put in puts), *((-put, lot, till) for put in puts), (fee, till, self.at(FEE, "cr", fact, None)):
            if amount > 0:
                yield Pair("cr", amount, source, sink, fact.event.get("order_id"), fact.place, fact.pilot)

    def announced(self, fact, rows):
        return [self.later(fact, order, old) for order, old, _, _ in rows]

    def unheard(self, fact, rows, put):
        if rows:
            yield self.announced(fact, rows)
        if len(rows) == 1:
            _, old, new, offer = rows[0]
            worth, tax = offer.waits
            left = nearest(abs(put) * worth, 1, abs(new - old) * (worth + tax) or 1)
            yield [max(worth // old - left, 0) if (put > 0) == (new > old) else 0]

    def later(self, fact, order, price=None):
        rest = [one for one in self.news[order] if one.order() > fact.order()]
        until = next((one.message.order() for one in rest if order in one.touched), None)
        told = [(one, fill) for one in rest if until is None or one.order() <= until for fill in one.fills if fill.order == order]
        return sum(fill.units for one, fill in told if price is None or price == fill.worth // (fill.units or 1) and one.stage(fill))

    def taxed_at_end(self, fact):
        told = collections.defaultdict(list)
        for fill in fact.fills:
            if fact.before(fill):
                told[fill.order].append(fill.worth)
        for order, back in fact.returned():
            for bids in self.bids.values():
                if told[order] and order in bids:
                    bids[order] = bids[order].divided(told[order], back)

    def ending(self, lot, fact):
        offers = [(self.bids[lot.lot].get(order), back) for order, back in fact.returned()] if lot.bids else []
        return Ending(lot, offers) if offers and all(offer for offer, _ in offers) else None

    def withdrawn(self, lot, fact, order, amount):
        offer = self.bids[lot].get(order, Offer(0, 0))
        worth, tax = offer.waits
        if not offer.worth:
            return self.share(lot, order, amount, True), 0, offer
        if amount - offer.over(amount) != worth + tax or amount < worth + tax and self.later(fact, order):
            return self.share(lot, order, amount, True), 0, self.bids[lot].pop(order)
        del self.bids[lot][order]
        return min(amount - worth, tax), max(-offer.over(amount), 0), Offer(0, 0)

    def share(self, lot, order, part, gross=False):
        bids, total = self.bids[lot], 0
        for name in [order] if order else list(bids):
            offer = bids.get(name, Offer(0, 0))
            worth, tax = offer.waits
            gone = min(part, worth + tax * gross)
            mine = 0
            if gone and gross:
                mine = nearest(tax, gone, worth + tax)
                bids[name] = Offer(worth - gone + mine, tax - mine, offer)
            elif gone:
                mine = offer.fill(gone)
            part, total = part - gone, total + mine
        return total

    def taxed(self, fact, where, amount, deal=None):
        if amount <= 0 or not where.bids:
            return 0
        total, own = 0, where.lot != "bids:faction"
        for fill in fact.fills:
            if (fill.side, fill.own) == ("buy", own) and deal in (None, self.deal(fact, fill)) and fill.number not in self.covered(fact):
                part = min(amount, fill.worth - self.levied[fact.id, fill.number])
                self.levied[fact.id, fill.number] += part
                amount, total = amount - part, total + self.share(where.lot, fill.order, part)
        total += self.share(where.lot, None, amount)
        self.veiled[where.key, "cr"] -= total
        return total

    def owing(self, fill):
        each = fill.worth // (fill.units or 1)
        return next((one for one in self.unpaid[fill.order] if one.gap.left and one.price in (None, each)), None)

    def covered(self, fact):
        if fact.id not in self.covers:
            groups = collections.defaultdict(list)
            for fill in fact.fills:
                groups[self.owing(fill)].append(fill)
            self.covers[fact.id] = {fill.number: (one, paid) for one, fills in groups.items() if one for fill, paid in zip(fills, one.paid(fills))}
        return self.covers[fact.id]

    def explained(self, where, unit, amount):
        ahead = self.ahead[where.key, unit]
        part = max(min(amount, ahead), 0) if amount > 0 else min(max(amount, ahead), 0)
        self.ahead[where.key, unit] -= part
        return amount - part

    def tell(self, fact):
        if fact.id.startswith("station-storage:"):
            self.counted.add(fact.id.split(":", 1)[1].rsplit(":", 2)[0])
        for order in fact.revoked:
            self.revoked.setdefault(order, fact.at)
        left, boarded = self.fleet.board(fact)
        told = [pair._replace(source=self.fleet.fitted(pair.source, boarded), sink=self.fleet.fitted(pair.sink, left)) for pair in self.unloaded(fact)]
        self.taxed_at_end(fact)
        told = [*self.new_prices(fact, told), *self.foreseen(fact, told)]
        if fact.id in self.nameless:
            if self.beyond(fact, told):
                self.notes[MIXED] += 1
            else:
                self.nameless.remove(fact.id)
        for pair in told:
            for where, way in ((pair.sink, 1), (pair.source, -1)):
                if where.early:
                    self.early(where, pair.unit, way * pair.amount)
        past = {self.deal(fact, fill) for fill in fact.fills if fact.before(fill)}
        told = sorted((pair for pair in self.cleared(fact, told) if pair.source.key != pair.sink.key), key=lambda pair: pair.deal not in past)
        only, scenes, once = self.only(told), collections.OrderedDict(), fact.id in self.deaths or fact.did(SCRAPPED) or fact.did(REFITTED)
        for pair in told:
            scenes.setdefault((only if once and not pair.deal else pair.order or only, pair.deal), []).append(pair)
        worked = ((pair.order or only, pair.deal) for pair in told if self.market(fact, pair)[1] == "job")
        main = (only, None) if once and (only, None) in scenes else next(worked, (only or fact.event.get("order_id"), None))
        if fact.works or once:
            scenes.setdefault(main, [])
        for key, part in scenes.items():
            Scene(self, fact, *key, part, key == main).tell()

    def foreseen(self, fact, told):
        due, late = self.drained(fact, {pair.deal for pair in told})
        came = self.entering(fact, told)
        for pair in told:
            if pair.source.lot == "bids:faction":
                part = min(late[pair.deal], pair.amount)
                late[pair.deal] -= part
                self.veiled[pair.source.key, "cr"] += part
                pair = pair._replace(amount=pair.amount - part)
            for where, other, way in (pair.sink, pair.source, 1), (pair.source, pair.sink, -1):
                own = min(due[where.lot, pair.unit, pair.deal], pair.amount) if way < 0 and not other.held else 0
                due[where.lot, pair.unit, pair.deal] -= own
                mine, side = self.market(fact, pair)
                if mine and (where.open or where.offered) and not where.early and not other.held and side in MARKET:
                    pair = pair._replace(amount=own + abs(self.explained(where, pair.unit, way * (pair.amount - own))))
            came[pair.source.lot, pair.unit] -= pair.amount
            unseen = pair.source.offered and pair.source.early
            if pair.amount and (not unseen or self.spare(fact, pair.source, pair.unit) + came[pair.source.lot, pair.unit] >= 0):
                yield pair
        for (_, unit, deal), left in due.items():
            where, cause = self.pledged(fact, unit), self.at("expense:market_purchase" if unit == "cr" else f"expense:cogs_volume:{unit[5:]}", unit, fact, fact.pilot)
            part = left - self.explained(where, unit, left)
            if part:
                yield Pair(unit, part, where, cause, None, None, fact.pilot, deal)

    def pledged(self, fact, unit):
        return self.at(f"asset:escrow:pilot:{fact.pilot}" if unit == "cr" else f"stock:market_escrow:{fact.pilot}:{fact.place}:{unit[5:]}", unit, fact, fact.pilot)

    def spare(self, fact, where, unit):
        offers = {name: offer for name, offer in self.bids[where.lot].items() if name}
        others = [] if not fact.touched or fact.touched & set(offers) else offers.values()
        return (self.lots[where.lot].holds[unit] if where.lot in self.lots else 0) - sum(sum(offer.waits) for offer in others)

    def entering(self, fact, told):
        came = collections.Counter()
        for pair in told:
            aside = self.market(fact, pair)[1] in ("set", "levy")
            came[self.pledged(fact, pair.unit).lot if aside else pair.sink.lot, pair.unit] += pair.amount * pair.source.held
        return came

    def drained(self, fact, deals):
        due, late = collections.Counter(), collections.Counter()
        for fill in fact.fills:
            covered, deal = fill.number in self.covered(fact), self.deal(fact, fill)
            deal = deal if deal in deals else None
            if not fill.own:
                late[deal] += fill.worth * covered
            elif fill.order and not covered and (fill.side == "buy" or fact.before(fill) or fill.order not in self.revoked):
                unit, amount = ("cr", fill.worth) if fill.side == "buy" else (fill.unit, fill.units)
                due[self.pledged(fact, unit).lot, unit, deal] += amount
        return due, late

    @staticmethod
    def only(told):
        orders = {pair.order for pair in told if pair.order}
        return orders.pop() if len(orders) == 1 else None

    def dealt(self, fact, made):
        made = [self.as_trade(fact, pair) for pair in made]
        made = [pair._replace(word="found") if pair.sink.offered and not pair.source.held and self.market(fact, pair)[1] in MARKET else pair for pair in made]
        made = self.helped(fact, list(self.listed(fact, list(self.apart(fact, self.filled(fact, made))))))
        for own, fewest in (True, 2), (False, 1):
            fills = [fill for fill in fact.fills if fill.own == own]
            deals = {self.deal(fact, fill) for fill in fills}
            parts = self.split(fact, own, fills, made) if len(deals) >= fewest else made
            if parts is None and len({deal[:3] for deal in deals}) >= fewest:
                self.notes[MIXED] += 1
            made = parts or made
        if fact.partner and self.beyond(fact, made):
            self.nameless.add(fact.id)
        return made

    def as_trade(self, fact, pair):
        cause = pair.sink if pair.source.held else pair.source
        traded = self.market(fact, pair)[0] is False and cause.role == "cause" and cause.account.split(":")[1] in TRADED
        return pair._replace(word=MARKET[(pair.unit == "cr") != pair.sink.held]) if traded else pair

    def beyond(self, fact, made):
        told, more = [fill for fill in fact.fills if fill.own], collections.Counter()
        for pair in made:
            own, side = self.market(fact, pair)
            more[side, pair.unit] += pair.amount if own and side in {fill.side for fill in told} and pair.unit != "cr" else 0
        for fill in told:
            more[fill.side, fill.unit] -= fill.units
        return +more

    def filled(self, fact, made):
        told = [fill for fill in fact.fills if fill.own and fill.order in fact.touched]
        for unit in sorted({"cr", *(fill.unit for fill in told)}) if told else ():
            made = self.recut(fact, unit, told, made)
        return made

    def recut(self, fact, unit, told, made):
        cash = unit == "cr"
        cause = self.at(("revenue:market_sale" if fact.did(CANCEL) else "expense:market_purchase") if cash else f"expense:cogs_volume:{unit[5:]}", unit, fact, fact.pilot)
        mine = [pair for pair in made if pair.unit == unit and (pair.source.offered or not pair.source.held) and (pair.sink.open or not pair.sink.held) and (pair.source.held or pair.sink.held)]
        rest = [pair for pair in made if all(pair is not one for one in mine)]
        outs = [[pair.amount, pair._replace(sink=cause)] for pair in mine if pair.source.held]
        ins = [[pair.amount, pair._replace(source=cause)] for pair in mine if pair.sink.held]
        for fill in told:
            paid = fill.worth * ((fill.side, fact.stage(fill)) != ("buy", OLDER))
            want, queue = [paid if cash else fill.units * (fill.unit == unit), None], outs if cash == (fill.side == "buy") else ins
            rest += [pair._replace(amount=amount, word=fill.side) for amount, _, (_, pair) in met([want], queue)]
            if want[0] and queue is outs:
                lot = self.pledged(fact, unit)
                lot.early = True
                rest.append(Pair(unit, want[0], lot, cause, None, None, fact.pilot, word=fill.side))
        return rest + [pair._replace(amount=amount) for amount, pair in outs + ins if amount]

    @staticmethod
    def market(fact, pair):
        if pair.source.held and pair.sink.held:
            return None, None
        held, cause, way = (pair.source, pair.sink, "out") if pair.source.held else (pair.sink, pair.source, "in")
        return not held.held or held.role == "gap" or "{pilot}" in held.row["account"], pair.word or Scene.word(fact, cause, way)

    def apart(self, fact, made):
        ours = [pair.source.open and pair.sink.bids and pair.sink.lot != "bids:faction" for pair in made]
        waits, cause = [worth for _, worth, _ in fact.waiting()], self.at("expense:market_purchase", "cr", fact, fact.pilot)
        loose = sum(pair.amount for pair in made if pair.source.open and pair.unit == "cr" and self.market(fact, pair)[1] == "set")
        room = sum(waits) if waits else sum(pair.amount for pair, our in zip(made, ours) if our) - max(self.fees(fact, made)[0] - loose, 0)
        for pair, our in zip(made, ours):
            over = max(pair.amount - room, 0) if our else 0
            room -= pair.amount - over if our else 0
            for amount, more in (pair.amount - over, {}), (over, {"sink": cause}), (over, {"source": cause}):
                if amount:
                    yield pair._replace(amount=amount, **more)

    def fees(self, fact, made):
        spent, charged = sum(pair.amount for pair in made if self.market(fact, pair)[1] == "spend:fee"), collections.Counter()
        for one in fact.results():
            charged[fact.ticket(one) in self.export.faction_orders] += centi(one.get("listing_fee") or 0)
        own = max(charged[False] - spent, 0)
        return own, max(sum(charged.values()) - spent, 0) - own

    def listed(self, fact, made):
        came = {(self.market(fact, pair)[1], pair.unit == "cr") for pair in made}
        seen, gone, shelves, fee = collections.Counter(), collections.Counter(), {}, self.fees(fact, made)[0]
        for pair in made:
            seen[pair.unit] += pair.amount if pair.source.held and pair.sink.held and pair.sink.lot else 0
            gone[pair.unit] += pair.amount if pair.source.held else 0
        for pair in made:
            word = self.market(fact, pair)[1]
            if pair.source.offered or word != "set" and not (word in MARKET and pair.source.held and fact.listed):
                yield pair
                continue
            if pair.unit == "cr":
                parts = self.bid(fact, pair.amount, min(pair.amount, fee), ("buy", False) in came, seen["cr"])
                fee -= parts[0][0]
            else:
                shelf = shelves.setdefault(pair.unit, self.shelf(fact, pair.unit, gone[pair.unit], seen[pair.unit], ("sell", True) in came))
                sold = min(shelf[0], pair.amount)
                rest = min(shelf[1], pair.amount - sold)
                shelves[pair.unit] = shelf[0] - sold, shelf[1] - rest
                parts = (rest, "set"), (pair.amount - rest, "sell")
            for amount, said in parts:
                if amount:
                    yield pair._replace(amount=amount, word=said)

    @staticmethod
    def shelf(fact, unit, gone, seen, paid):
        sold, listed = fact.units("quantity_filled", item=unit[5:]), fact.proven("quantity_listed")
        if listed is not None:
            return sold or 0, max(fact.units("quantity_listed", item=unit[5:]) - seen, 0)
        return (sold or 0, gone) if sold is not None or not (seen or paid) else (gone, 0)

    @staticmethod
    def bid(fact, amount, fee, came, seen):
        waits = list(fact.waiting())
        worth, tax = (sum(one[at] for one in waits) for at in (1, 2))
        left = amount - fee
        short = max(worth - seen, 0)
        if not fact.repriced() and (came or fact.units("quantity_filled")):
            tax = min(tax, max(left - short, 0))
            rest = min(left - tax, short)
        else:
            tax = max(left - short, 0) if worth or seen else 0
            rest = left - tax
        return (fee, "spend:fee"), (rest, "set"), (tax, "levy"), (left - rest - tax, "buy")

    def helped(self, fact, made):
        def paid(pair, word):
            return pair.unit == "cr" and self.market(fact, pair) == (True, word)
        for word, price, bonus in fact.prices():
            more = sum(pair.amount for pair in made if paid(pair, word)) - price
            if more != bonus:
                self.notes["a sale, a fare or a delivery brought another sum than its answer says, so a fee or a bonus of the Galactic Reserve may hide in it"] += 1
            elif bonus:
                parts = []
                for pair in made:
                    part = min(bonus, pair.amount) if paid(pair, word) and pair.sink.held else 0
                    bonus -= part
                    parts += [pair._replace(amount=amount, word=said) for amount, said in ((pair.amount - part, pair.word), (part, "collect:support")) if amount]
                made = parts
        return made

    def deal(self, fact, fill):
        return fill.party, fill.unit, fill.number if self.export.member(fill.party, fact.at) else None, fact.stage(fill)

    def split(self, fact, own, fills, made):
        sides, queues, wants, rest = {fill.side for fill in fills}, collections.defaultdict(list), collections.defaultdict(list), []
        for pair in made:
            mine, side = self.market(fact, pair)
            (queues[side, pair.unit] if mine == own and side in sides else rest).append([pair.amount, pair])
        worth = sum(fill.worth for fill in fills if fill.side == "buy")
        tax = max(sum(amount for amount, _ in queues["buy", "cr"]) - worth, 0) if worth and not any(fill.order for fill in fills) else 0
        for fill, share in zip(fills, shares(tax, [fill.worth * (fill.side == "buy") for fill in fills])):
            wants[fill.side, fill.unit].append([fill.units, fill])
            wants[fill.side, "cr"].append([fill.worth + share, fill])
        if any(queue and sum(amount for amount, _ in queue) != sum(amount for amount, _ in wants[key]) for key, queue in queues.items()):
            return None
        dealt = [pair._replace(amount=amount, deal=self.deal(fact, fill)) for key, queue in queues.items() for amount, (_, fill), (_, pair) in met(wants[key], queue)]
        return [pair for _, pair in rest] + dealt

    def unproven(self, fact, pair):
        source, sink = pair.source, pair.sink
        if not any(where.role in ("cash", "goods") and not where.lot for where in (source, sink)):
            self.renamed[pair.unit, source.account, sink.account] += pair.amount
        elif source.role in ("between", "plant") or source.row.get("begins", "plant") != "plant":
            yield pair._replace(source=self.nobody(fact, pair.unit))
        elif sink.role in ("between", "guest") or not sink.held and Scene.word(fact, sink, "out").split(":")[0] in ("lose", "forfeit"):
            yield pair._replace(sink=self.nobody(fact, pair.unit))
        else:
            yield pair

    def cleared(self, fact, told):
        if not any("gap" in (pair.source.role, pair.sink.role) for pair in told):
            return told
        wallet, nobody = self.wallet(fact), self.nobody(fact, "cr")
        told = [pair for pair in told if {pair.source.role, pair.sink.role} != {"gap"}]
        for how, mine, other in (("missing", "source", "sink"), ("found", "sink", "source")):
            loose = collections.OrderedDict()
            for pair in told:
                if getattr(pair, mine).role == "gap":
                    key = getattr(pair, other).key, pair.word, pair.deal
                    loose[key] = pair._replace(amount=pair.amount + (loose[key].amount if key in loose else 0))
            told = [pair for pair in told if getattr(pair, mine).role != "gap"]
            loose = [pair._replace(amount=pair.amount - self.repeated(fact, pair)) for pair in loose.values()]
            gaps = self.unsolved(fact, how, "cr", {wallet.place}, sum(pair.amount for pair in loose))
            for pair in loose:
                left = pair.amount
                for gap in gaps:
                    part = min(left, gap.left)
                    if part:
                        gap.left -= part
                        left -= part
                        told.append(pair._replace(amount=part, **{mine: getattr(pair, mine).explaining(gap)}))
                if left:
                    self.notes["a receipt names more money than was seen to move since its command"] += 1
                    told.append(pair._replace(amount=left, **{mine: wallet}))
                    told.append(pair._replace(amount=left, **{mine: nobody, other: wallet}))
        return told

    def unsolved(self, fact, how, unit, places, amount):
        since = min([self.export.since(fact), *(self.revoked[fill.order] for fill in fact.fills if fill.order in self.revoked)])
        fits = [gap for gap in self.gaps if gap.left and gap.at >= since and (gap.how, gap.unit) == (how, unit) and places & {gap.where.place, gap.where.lot}]
        return sorted(fits, key=lambda gap: (gap.left != amount, gap.at, gap.id))

    def shown(self, look):
        return Fact(look.id, look.at, self.export.received.get(look.id, self.export.snapshot), look.id)

    def count(self, look):
        shown, data, rest = self.shown(look), {}, collections.defaultdict(lambda: collections.defaultdict(list))
        for place, seen in look.places.items():
            first, owner = place not in self.counted, place.split(":")[-1]
            self.counted.add(place)
            ours = collections.Counter(seen)
            for lot in self.lots.values():
                if lot.begins == "custody" and lot.place == place:
                    ours.subtract(lot.holds)
            booked = {unit for (where, unit), amount in self.free.items() if where == place and amount}
            for unit in sorted({*seen, *booked} - {unit for where, unit, start, end in self.travels if where == place and start <= look.at < end}):
                if ours[unit] < 0:
                    self.notes["goods of others were not seen where they should be"] += 1
                units = max(ours[unit], 0)
                add(data, unit, line(unit, units, {"place": place}))
                if first and units > self.free[place, unit]:
                    more = units - self.free[place, unit]
                    self.held(rest[owner if owner in self.export.joined else None], place, unit, more)
                    self.ahead[("cash" if unit == "cr" else "goods", place, None), unit] += more
                    self.free[place, unit] = units
                    self.heard[place] = max(self.heard[place], shown.received)
                if units != self.free[place, unit]:
                    self.doubted.setdefault(place, look.at)
        for pilot, held in rest.items():
            if pilot is None:
                self.put(shown, "open", "open", held, effective=self.export.start)
            else:
                self.brought(shown, held, pilot, self.export.joined[pilot])
        if data:
            self.put(shown, "count", "count", data, known=max(self.heard[place] for place in look.places))

    def vouched(self):
        first = {}
        for look in self.export.looks:
            for place in look.places:
                first.setdefault(place, look)
        return {place: look for place, look in first.items() if look.at < self.doubted.get(place, look.at + 1)}

    def unloaded(self, fact):
        stored = collections.Counter({f"item:{one['item_id']}": int(one["quantity"]) for one in fact.proven("cargo_to_storage") or []})
        everything = fact.did(REFITTED)
        for pair in filter(None, self.pairs[fact.id]):
            part = min(pair.amount, pair.amount if everything else stored[pair.unit]) if (pair.sink.lot or "").startswith("fitted:") else 0
            if part:
                stored[pair.unit] -= part
                locker = self.at(f"stock:pilot_storage:{fact.pilot}:{fact.place}:{pair.unit[5:]}", pair.unit, fact, fact.pilot)
                locker.early = True
                yield pair._replace(amount=part, sink=locker)
            if pair.amount > part:
                yield pair._replace(amount=pair.amount - part)

    def stand(self, fact, parts, pilot=None, when=None, look=None):
        opens, lots, fresh = collections.defaultdict(list), collections.OrderedDict(), fact.at <= (when or self.export.start) + DAY
        for where, unit, amount in parts:
            amount -= self.ahead.pop((where.key, unit), 0)
            if amount < 0 and where.role != "claim":
                self.strange(fact, "missing", [(where, unit, -amount)], {})
            elif amount and where.role == "claim":
                need((amount < 0) == (where.row["as"] == "payable"), f"{where.account}: {amount} is no {where.row['as']}")
                opens["balances"].append({"as": where.row["as"], "lot": where.lot, "party": where.row["party"], "amount": str(abs(amount))})
            elif amount and where.role == "plant":
                kind, base = where.lot.split(":")[:2]
                opens["plant"].append({"lot": where.lot, "item": kind, "place": base, "amount": str(amount)})
                self.lots[where.lot] = Plant(kind, where.place)
            elif amount and unit == "cr" and not fresh:
                self.strange(fact, "found", [(where, unit, amount)], {})
            elif amount:
                place = where.place or ("treasury" if unit == "cr" else "elsewhere")
                self.held(opens, place, unit, amount)
                if where.lot:
                    lots.setdefault(where.lot, (where, []))[1].append((place, unit, amount))
                else:
                    self.shift(where, unit, amount)
        if pilot is None:
            asserted = all(where.row.get("basis") == "asserted" for where, _, _ in parts)
            basis = {"basis": "asserted"} if asserted else {}
            if look:
                self.put(fact, f"open/{look.id}", "open", opens, rests=[self.shown(look)], effective=self.export.start, observed=look.at)
            elif opens:
                self.put(fact, "open", "open", {**opens, **basis}, effective=self.export.start)
        else:
            self.brought(fact, opens, pilot, when)
        for where, held in lots.values():
            self.enter(fact, where, held, {}, effective=self.export.start if pilot is None else when)

    @staticmethod
    def held(opens, place, unit, amount):
        if unit == "cr":
            opens["balances"].append({"as": "cash", "place": place, "amount": str(amount)})
        else:
            opens["goods"].append({"item": unit[5:], "units": str(amount), "place": place, "amount": None})

    def brought(self, fact, opens, pilot, when):
        who = {"party": pilot, "actor": pilot}
        things = {name: opens[name] for name in ("goods", "plant") if opens.get(name)}
        if things:
            self.put(fact, "gain", "gain", {"how": "contributed", **things}, who, effective=when)
        if opens.get("balances"):
            need(all(one["as"] == "cash" for one in opens["balances"]), f"{fact.id}: a pilot brings more than cash and goods")
            self.put(fact, "collect", "collect", {"from": [{"as": "contributed", "party": pilot}], "to": opens["balances"]}, who, effective=when)

    def there(self, fact, lot, item, given=None, pilot=None):
        if lot in self.lots:
            return
        item = self.ended.get(lot, item)
        plant, joined = [{"lot": lot, "item": item, "amount": None}], self.export.joined.get(pilot)
        if lot in self.ended:
            self.put(fact, "found", "gap", {"how": "found", "goods": [{"item": item, "units": "1", "lot": lot}]}, {"actor": pilot})
        elif given:
            self.put(fact, "given", "gain", {"how": "given", "plant": plant}, {"party": "reserve", "actor": pilot}, rests=[given], effective=given.at)
        elif joined:
            self.brought(fact, {"plant": plant}, pilot, joined)
        else:
            self.put(fact, "open", "open", {"plant": plant}, effective=self.export.start)
        self.lots[lot] = Plant(item)

    def leaves(self, fact, lot, *who):
        self.there(fact, lot, *who)
        self.ended[lot] = self.lots.pop(lot).item

    def enter(self, fact, where, held, at, party=None, **clocks):
        lot, begins, rest = where.lot, where.row["begins"], held
        if lot not in self.lots:
            need(held or begins != "plant", f"{fact.id}: something leaves {lot}, and nobody put it there")
            first, rest = self.launched(*held) if begins == "plant" else (held, [])
            self.lots[lot] = Lot(begins, where.place, party)
            self.put(fact, f"begin/{lot}", "begin", {"as": begins, **self.lines(first)}, {**at, "lot": lot, "place": where.place, "party": party}, **clocks)
        if rest:
            self.put(fact, f"into/{lot}", "move", {**self.lines(rest), "to": {"lot": lot}}, at, **clocks)
        for _, unit, amount in held:
            self.shift(where, unit, amount)

    @staticmethod
    def launched(first, *others):
        place, unit, amount = first
        return [(place, unit, 1)], [*([(place, unit, amount - 1)] if amount > 1 else []), *others]

    @staticmethod
    def lines(held):
        data = {}
        for place, unit, amount in held:
            add(data, unit, line(unit, amount, {"place": place}))
        return data

    def entrust(self, fact, lot, place, party, goods, terms, at):
        data = {"as": "custody", "goods": [{"item": unit[5:], "units": str(units)} for unit, units in goods]}
        data |= {name: str(amount) for name, amount in terms.items() if amount}
        self.lots[lot] = Lot("custody", place, party)
        self.lots[lot].holds.update(dict(goods))
        self.put(fact, f"begin/{lot}", "begin", data, {**at, "lot": lot, "place": place, "party": party})

    def strange(self, fact, how, parts, at, when=None, slot=None):
        rests = [(where, unit, abs(self.explained(where, unit, amount if how == "found" else -amount))) for where, unit, amount in parts]
        self.unknown(fact, how, [part for part in rests if part[2]], at, when, slot)

    def unknown(self, fact, how, parts, at, when=None, slot=None):
        data, when = {"how": how}, fact.at if when is None else when
        for where, unit, amount in parts:
            if where.lot and where.lot not in self.lots:
                self.enter(fact, where, [], at)
            add(data, unit, line(unit, amount, where.hold))
            self.doubted.setdefault(where.place, when)
            self.shift(where, unit, amount if how == "found" else -amount)
        gaps = [Gap(None, when, how, where, unit, amount) for where, unit, amount in parts]
        if parts:
            id = self.put(fact, slot or how, "gap", data, at, effective=when)
            for gap in gaps:
                gap.id = id
        self.gaps += gaps
        return gaps

    def open(self):
        export, start = self.export, Fact("opening", self.export.start, self.export.start)
        parts, guests = [], collections.Counter()
        for row in export.tables["balances"]:
            need(row["basis"] in export.register.bases, f"{row['account_id']}: unknown basis {row['basis']}")
            if int(row["opening_scaled"]) and export.register.bases[row["basis"]] is None:
                self.notes[f"{row['account_id']} held amounts of basis {row['basis']} before the books"] += 1
        for (account, unit), amount in export.opening(self.now).items():
            if unit in ("usd", "tokens"):
                continue
            where = self.at(account, unit, start, None)
            if where.role == "guest":
                guests[unit] -= amount
            elif where.role == "between" or (where.role == "plant" and unit != "cr") or (amount < 0 and where.row.get("begins") == "plant"):
                self.notes[f"{account} held {amount} before the books"] += 1
            elif where.role == "plant":
                where.place = account.split(":")[3] if account.count(":") > 2 else "elsewhere"
                where.lot = where.lot if where.row["lot"] == "station:{base}" else f"{where.lot.split(':')[0]}:{where.place}:before"
                parts.append((where, unit, amount))
            elif where.role not in ("cause", "estimate"):
                parts.append((where, unit, amount))
        parts, custody = self.lent(self.merged(parts), guests)
        looks = collections.OrderedDict()
        for part in self.roots(start, list(self.above(parts))):
            look = None if part[0].lot else export.vouched.get(part[0].place)
            looks.setdefault(look and look.id, (look, []))[1].append(part)
        for look, some in looks.values():
            self.hears = self.shown(look).received if look else 0
            self.stand(start, some, look=look)
        for place, unit, units in custody:
            self.entrust(start, f"custody:{place}:{unit[5:]}", place, None, [(unit, units)], {}, {})

    def above(self, parts):
        for where, unit, amount in parts:
            if amount < 0 and where.role != "claim":
                self.early(where, unit, -amount)
                self.notes["ecdysis held less than nothing in a place when the books began, so it opens empty"] += 1
            else:
                yield where, unit, amount

    @staticmethod
    def merged(parts):
        sums = collections.OrderedDict()
        for where, unit, amount in parts:
            old = sums.get((where.key, unit), (where, unit, 0))
            sums[where.key, unit] = (where, unit, old[2] + amount)
        return [one for one in sums.values() if one[2]]

    @staticmethod
    def lent(parts, guests):
        custody, own = [], []
        for where, unit, amount in parts:
            part = max(min(amount, guests[unit]), 0) if (where.place or "").startswith("hold:") else 0
            if part:
                guests[unit] -= part
                custody.append((where.place, unit, part))
            own.append((where, unit, amount - part))
        return [one for one in own if one[2]], custody

    def roots(self, start, parts):
        cleared, since = collections.Counter(), {}
        for fact in self.facts:
            for _, leg in fact.legs:
                if leg.get("suspense_root_id") and leg["amount"] > 0:
                    cleared[leg["suspense_root_id"]] += leg["amount"]
                    since[fact.pilot] = min(self.export.since(fact), since.get(fact.pilot, fact.at))
        for row in self.export.tables["suspense_roots"]:
            amount = int(row["remaining_scaled"]) + cleared[row["root_id"]]
            if amount and since.get(row["scope_key"], start.at + 1) <= int(row["opened_at_ms"]) <= start.at:
                where = self.at(f"{WALLET}{row['scope_key']}", "cr", start, None)
                how, sign = ("missing", 1) if row["direction"] == "expense" else ("found", -1)
                parts = self.merged([*parts, (where, "cr", sign * amount)])
                self.shift(where, "cr", -sign * amount)
                id = self.put(start, f"{how}/{row['source_group_id'].replace('|', '/')}", "gap", {"how": how, "cash": [line("cr", amount, where.hold)]})
                self.gaps.append(Gap(id, start.at, how, where, "cr", amount))
        return parts

    def crossed(self):
        pilots, spots = self.export.pilots, collections.OrderedDict()
        for fact in self.facts:
            for at, pair in enumerate(self.pairs[fact.id]):
                own, side = self.market(fact, pair)
                if "between" in (pair.source.role, pair.sink.role):
                    came = pair.source.role == "between"
                    own, side = "{pilot}" in (pair.sink if came else pair.source).row["account"], "sell" if (pair.unit == "cr") == came else "buy"
                if side in MARKET and "gap" not in (pair.source.role, pair.sink.role):
                    spots.setdefault((fact, side, own, pair.deal), []).append((at, pair))
        trades = []
        for (fact, side, own, deal), at in spots.items():
            goods, named = collections.Counter(), self.peer(fact, deal)
            for _, pair in at:
                goods[pair.unit] += pair.amount if pair.source.held or pair.sink.held else 0
            cash = goods.pop("cr", 0)
            offer = deal[2] if deal and deal[1] is None else None
            trades.append(Trade(fact, side, fact.pilot if own else FACTION, pilots.get(named, named), offer, tuple(sorted(goods.items())), cash, at))
        called = {trade.named for trade in trades}
        sold = collections.defaultdict(list)
        inside = [trade for trade in trades if trade.who == FACTION or trade.who in called or self.export.member(trade.named, trade.fact.at)]
        for at, trade in enumerate(inside):
            if trade.side == "sell":
                sold[trade.offer, trade.goods].append((at, trade))
        fits = [((sell.named != buy.who) + (buy.named != sell.who), abs(sell.fact.at - buy.fact.at), to, at) for to, buy in enumerate(inside) if buy.side == "buy"
                for at, sell in sold[buy.offer, buy.goods] if self.fits(sell, buy)]
        done = set()
        for _, _, to, at in sorted(fits):
            if not done & {to, at}:
                done |= {to, at}
                self.exchange(inside[at], inside[to])

    def one_sided(self):
        alone = {(fact.id, pair.deal) for fact in self.facts for pair in self.pairs[fact.id]
                 if pair and self.market(fact, pair)[1] in MARKET and self.export.member(self.peer(fact, pair.deal), fact.at)}
        if alone:
            self.notes["only one side of a trade inside the group is known, so it stands as a trade with nobody named"] += len(alone)

    def fits(self, sell, buy):
        both = (sell, buy), (buy, sell)
        return (sell.who != buy.who and sell.cash <= buy.cash and (sell.cash == buy.cash or sell.cash and sell.goods)
                and all(one.named in (None, other.who) or other.who == FACTION for one, other in both)
                and any(self.export.member(one.named, one.fact.at) for one in (sell, buy)))

    def exchange(self, sell, buy):
        def queue(trade, held, cash):
            return [[pair.amount, pair] for _, pair in trade.spots if getattr(pair, held).held and (pair.unit == "cr") == cash]
        out, into, paid, got = queue(sell, "source", False), queue(buy, "sink", False), queue(buy, "source", True), queue(sell, "sink", True)
        goods = [(amount, gave, came) for unit, _ in sell.goods for amount, (_, gave), (_, came) in met(*([one for one in side if one[1].unit == unit] for side in (out, into)))]
        price = [(amount, gave, came) for amount, (_, gave), (_, came) in met(paid, got)]
        for trade in (sell, buy):
            for at, _ in trade.spots:
                self.pairs[trade.fact.id][at] = None
        self.pairs[buy.fact.id] += [pair._replace(amount=left, word="spend:fee:market", deal=None) for left, pair in paid if left]
        if goods:
            self.carry(sell.fact, buy.fact, buy.who if sell.who == FACTION else sell.who, goods, price)
        else:
            self.carry(buy.fact, sell.fact, buy.who, price)

    def carry(self, giver, taker, actor, goods, price=()):
        clocks, first = {"effective": min(giver.at, taker.at), "observed": max(giver.seen_at, taker.seen_at)}, min(giver, taker, key=Fact.order)
        both, moved, loads = (giver, taker, *self.rests[giver.id], *self.rests[taker.id]), self.gifts[first.id], collections.OrderedDict()
        received = max(one.received for one in both)
        for one, two, passes in (giver, taker, goods), (taker, giver, price):
            for amount, gave, got in passes:
                moved += [(gave.source, gave.unit, -amount, received, one, gave.deal), (got.sink, got.unit, amount, received, two, got.deal)]
                self.travels += [(gave.source.place, gave.unit, first.at, one.at), (got.sink.place, got.unit, first.at, two.at)]
        for amount, gave, got in goods:
            add(loads.setdefault(got.sink.key, (got.sink, {}))[1], gave.unit, line(gave.unit, amount, gave.source.hold))
        paid = [{**line("cr", amount, gave.source.hold), "to": got.sink.hold} for amount, gave, got in price]
        for number, (sink, data) in enumerate(loads.values()):
            price = {"cash": paid} if paid and number == 0 else {}
            self.put(giver, f"give/{taker.id}", "move", {**data, **price, "to": sink.hold}, {"actor": actor}, both, **clocks)

    def between(self):
        gives, gets, pilots = collections.defaultdict(list), [], self.export.pilots
        for fact in self.facts:
            fueled = "spacemolt/refuel" in fact.causes and self.export.member(fact.args.get("target"), fact.at)
            for at, pair in enumerate(self.pairs[fact.id]):
                if pair is None or "gap" in (pair.source.role, pair.sink.role):
                    continue
                side = self.market(fact, pair)[1]
                if pair.sink.role == "between" or fueled and side == "missing":
                    other = fact.other("target")
                    gives[pair.unit, pair.amount].append((fact, at, pair, pilots.get(other, other)))
                if pair.source.role == "between":
                    other = fact.other("senderId", "sender")
                    gets.append((fact, at, pair, pilots.get(other, other)))
                elif side == "found" and pair.unit == "item:fuel" and pair.sink.held:
                    gets.append((fact, at, pair, FUELED))
        moves = collections.OrderedDict()
        for get in gets:
            taker = get[0].pilot
            for give in gives[get[2].unit, get[2].amount]:
                giver = give[0].pilot
                known = give[3] == taker and give[0].at <= get[0].at + TICK if get[3] == FUELED else get[3] in (None, giver) and give[3] in (None, taker)
                if giver != taker and known:
                    gives[get[2].unit, get[2].amount].remove(give)
                    moves.setdefault((give[0], get[0]), []).append((give[2].amount, give[2], get[2]))
                    self.pairs[give[0].id][give[1]] = self.pairs[get[0].id][get[1]] = None
                    break
        for (giver, taker), goods in moves.items():
            self.carry(giver, taker, giver.pilot, goods)

    def peer(self, fact, deal):
        return deal[0] if deal else fact.other() or (None if fact.id in self.nameless else fact.partner)

    def party(self, fact, deal=None):
        return self.outsider(self.peer(fact, deal), fact.at)

    def outsider(self, name, at):
        return None if name is None or self.export.member(name, at) else self.export.spelled(name)

    @staticmethod
    def stated(fact, name):
        return centi(fact.named(name) or 0)
