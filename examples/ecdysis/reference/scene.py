"""Tells what one fact did for one order. The words come from accounts.json."""
import collections

from jobs import Jobs
from losses import Losses
from pairs import Cell, Pair, Plant, add, line
from rows import need
from said import ACCEPTED, MARKET

STAYS = ("bid", "ask", "reserve", "plant")
FEE = "expense:exchange_or_service_fee"
PAYERS = {"grant": "reserve", "support": "reserve", "recovery:insurance": "insurer"}
CLAIMS = {(-1, True): "advance", (-1, False): "payable", (1, True): "unearned", (1, False): "receivable"}


class Scene(Losses, Jobs):
    def __init__(self, story, fact, order, deal, told, lead):
        self.story, self.fact, self.order, self.deal, self.partner, self.lead = story, fact, order, deal, story.party(fact, deal), lead
        self.pilot = next((pair.pilot for pair in told if pair.pilot), fact.pilot)
        self.base = next((pair.base for pair in told if pair.base), None) or fact.place
        self.passes, self.words = [], collections.defaultdict(list)
        for pair in self.parted(told):
            source, sink = pair.source, pair.sink
            if source.role == "guest":
                self.words["accept"].append((pair, sink))
            elif sink.role == "guest":
                self.words["guest"].append((pair, source))
            elif source.role == "between":
                self.words["received"].append((pair, sink))
            elif sink.role == "between":
                self.words["given"].append((pair, source))
            elif source.held and sink.held:
                self.passes.append(pair)
            elif sink.held:
                self.words[pair.word or self.word(fact, source, "in")].append((pair, sink))
            elif source.held:
                self.words[pair.word or self.word(fact, sink, "out")].append((pair, source))
            else:
                self.words["charge"].append((pair, sink))

    def parted(self, told):
        sold = {pair.source.key for pair in told if pair.sink.held and not pair.source.held and self.word(self.fact, pair.source, "in").startswith("sell")}
        for pair in told:
            if pair.source.held or pair.sink.held or pair.source.key in sold and self.word(self.fact, pair.sink, "out") == "spend:fee":
                yield pair
            else:
                purse = self.story.purse(self.fact, pair)
                yield from (pair._replace(sink=purse), pair._replace(source=purse))

    @staticmethod
    def reading(fact, cause):
        case = next((case for case in cause.row.get("when", []) if fact.causes & set(case["causes"])), {})
        return {**cause.row, **case}

    @classmethod
    def word(cls, fact, cause, way):
        return cls.reading(fact, cause)[way]

    def payer(self, parts):
        causes = [cause for pair, _ in parts for cause in (pair.source, pair.sink) if cause.role == "cause"]
        named = (self.reading(self.fact, cause).get("party") for cause in causes)
        return next(filter(None, named), None) or self.partner

    def tell(self):
        self.first()
        self.orders()
        self.custody()
        self.entrusted()
        self.casualty()
        self.shot_down()
        self.razed()
        self.insure()
        self.work()
        self.trades()
        self.gifts()
        self.reserves()
        self.called_off()
        self.passed()
        self.cheaper()
        self.launched()
        self.refitted()
        self.scrapped()
        self.plain()
        for how in ("found", "missing"):
            parts = [(where, pair.unit, pair.amount) for pair, where in self.words.pop(how, [])]
            for where, _, amount in parts:
                if where.gap:
                    where.gap.left += amount
            parts = [part for part in parts if part[0].role != "gap"]
            self.story.strange(self.fact, how, [part for part in parts if self.owns(part[0])], self.dims())
            self.story.strange(self.fact, how, [part for part in parts if not self.owns(part[0])], {}, slot=f"{how}/shared")
        left = sorted(word for word, parts in self.words.items() if parts)
        need(not left, f"{self.fact.id}: nobody handles {', '.join(left)}")

    def owns(self, where):
        return self.pilot is None or self.pilot in (where.lot or where.place).split(":")

    def dims(self, **more):
        return {"place": self.base, "purpose": self.order, "actor": self.pilot, **more}

    def put(self, slot, kind, data, when=None, **more):
        return self.story.put(self.fact, slot, kind, data, self.dims(**more), effective=when)

    def split(self, word):
        parts = self.words.pop(word, [])
        return [part for part in parts if part[0].unit != "cr"], [part for part in parts if part[0].unit == "cr"]

    def goods(self, parts, way, **more):
        sums = collections.OrderedDict()
        for pair, where in parts:
            self.story.shift(where, pair.unit, way * pair.amount)
            sums[pair.unit, where.key] = where, sums.get((pair.unit, where.key), (where, 0))[1] + pair.amount
        return [line(unit, amount, where.hold, **more) for (unit, _), (where, amount) in sums.items()]

    def money(self, parts, way, when=None):
        when = self.fact.at if when is None else when
        sums = collections.OrderedDict()
        for pair, where in parts:
            self.story.shift(where, "cr", way * pair.amount)
            old = sums.get(where.key, (where, 0))
            sums[where.key] = (where, old[1] + pair.amount)
        moments = ((self.purse(where, amount), when if where.role == "claim" else self.moment(where)) for where, amount in sums.values())
        return [one if at == when else self.waiting(one, at, way, at < when) for one, at in moments]

    def moment(self, where):
        return where.gap.at if where.role == "gap" else self.fact.at

    def timed(self, parts):
        times = collections.OrderedDict()
        for part in parts:
            times.setdefault(self.moment(part[1]), []).append(part)
        return times.items()

    def waiting(self, one, at, way, early):
        word, party = CLAIMS[way, early], self.partner
        claim = {"as": word, "lot": f"{'purchase' if way < 0 else 'sale'}:{self.fact.id}", **({"party": party} if party else {}), "amount": one["amount"]}
        kind = "apply" if one["as"] == "gap" else "pay" if way < 0 else "collect"
        there = {"place": self.story.lots[one["lot"]].place} if "lot" in one else {}
        self.put(word, kind, dict(zip(("from", "to"), ([one], [claim])[::-way])), when=at, party=party, **there)
        return dict(claim)

    def cash(self, parts):
        lines = self.money(parts, -1)
        need(all(one["as"] == "cash" for one in lines), f"{self.fact.id}: only cash can be set aside or lost")
        return {"cash": [{key: one[key] for key in ("place", "amount")} for one in lines]} if lines else {}

    def begun(self, slot, data, parts, to, **more):
        self.put(slot, "begin", {**data, **self.cash([part for part in parts if part[1].role != "gap"])}, **more)
        early = [part for part in parts if part[1].role == "gap"]
        if early:
            amount = str(sum(pair.amount for pair, _ in early))
            self.put(f"{slot}/paid", "collect" if to["as"] == "escrow" else "apply", {"from": self.money(early, -1), "to": [{**to, "amount": amount}]})

    def purse(self, where, amount):
        if where.role == "cash":
            return {"as": "cash", "place": where.place, "amount": str(amount)}
        if where.role == "escrow":
            return {"as": "escrow", "lot": where.lot, "amount": str(amount)}
        if where.role == "claim":
            return {"as": where.row["as"], "lot": where.lot, "party": where.row["party"], "amount": str(amount)}
        need(where.role == "gap" and where.gap, f"{self.fact.id}: nobody knows a purse for {where.account}")
        return {"as": "gap", "of": where.gap.id, **where.gap.where.hold, "amount": str(amount)}

    def first(self):
        parts, late = [], []
        for pair, where in self.words.pop("open", []):
            (parts if pair.sink is where else late).append((pair, where))
        self.words["missing"] += late
        if not parts:
            return
        pilot = self.pilot
        own = [(where, pair.unit, pair.amount) for pair, where in parts]
        personal = pilot is not None and all(self.owns(where) for where, _, _ in own)
        joined = self.story.export.joined.get(pilot) if personal else None
        self.story.stand(self.fact, own, pilot if joined else None, joined)

    def orders(self):
        story, fact = self.story, self.fact

        def waiting(pair):
            account = f"asset:escrow:pilot:{pair.pilot}" if pair.unit == "cr" else f"stock:market_escrow:{pair.pilot}:{self.base}:{pair.unit[5:]}"
            return story.at(account, pair.unit, fact, pair.pilot)

        for word, way in ("set", 1), ("unset", -1):
            for pair, where in self.words[word]:
                story.early(where, pair.unit, way * pair.amount * where.offered)
            self.words[word] = [part for part in self.words[word] if not part[1].offered]
        levied = 0
        for word in "set", "levy":
            for pair, _ in self.words.pop(word, []):
                lot = waiting(pair)
                self.passes.append(pair._replace(sink=lot))
                if word == "set":
                    story.early(lot, pair.unit, pair.amount)
                else:
                    levied += pair.amount
                    story.veiled[lot.key, "cr"] += pair.amount
        earlier = any(fact.before(fill) for fill in fact.fills)
        self.taxes(earlier)
        ends, passes, self.passes = {}, self.passes, []
        for pair in passes:
            part = self.within(ends, pair.source, pair, pair.sink, pair.amount)
            self.passes += [pair._replace(amount=part)] * (part > 0)
            story.early(pair.source, pair.unit, pair.amount - part)
        for pair, where in self.words.pop("unset", []):
            lot = waiting(pair)
            gone = sum(one.amount for one in self.passes if (one.source.key, one.unit) == (lot.key, pair.unit))
            has = story.lots[lot.lot].holds[pair.unit] - gone if lot.lot in story.lots and where.key != lot.key else 0
            part = self.within(ends, lot, pair, where, max(has, 0))
            if part:
                self.passes.append(pair._replace(amount=part, source=lot))
                story.early(lot, pair.unit, -part)
        for end in filter(None, ends.values()):
            if end.most and end.purse:
                pair = Pair("cr", end.most, end.lot, end.purse, None, None, None)
                self.passes.append(pair)
                self.words["missing"].append((pair, end.purse))
                story.early(end.lot, "cr", -end.most)
        self.offered(levied)
        self.taxes(not earlier)

    def taxes(self, now):
        if now:
            self.words["buy"] = [(pair._replace(amount=pair.amount + self.story.taxed(self.fact, where, pair.amount, pair.deal)), where) for pair, where in self.words["buy"]]
            paid = [number for number, (_, where) in enumerate(self.words["buy"]) if where.bids]
            if paid and self.fact.revoked:
                pair, lot = self.words["buy"][paid[-1]]
                more = sum(self.story.corrected(lot.lot, self.fact))
                self.words["buy"][paid[-1]] = pair._replace(amount=pair.amount - more), lot
                self.story.veiled[lot.key, "cr"] += more

    def within(self, ends, lot, pair, where, has):
        if lot.key not in ends:
            ends[lot.key] = self.story.ending(lot, self.fact)
        part, less = ends[lot.key].take(pair.amount, where) if ends[lot.key] else (min(pair.amount, has), 0)
        for word, amount in ("less", less), ("found", pair.amount - part - less):
            if amount:
                self.words[word].append((pair._replace(amount=amount), where))
        return part

    def cheaper(self):
        parts = self.words.pop("less", [])
        if parts:
            moves = [{"unit": "cr", "amount": one["amount"], "from": {"account": "expense:fee"}, "to": {"account": "asset:cash", "place": one["place"]}} for one in self.money(parts, 1)]
            self.put("less", "post", {"moves": moves, "note": "What this offer gave back shows that its fills took less tax than estimated"})

    def offered(self, levied):
        story, fact, name, sums, lots = self.story, self.fact, self.fact.named("order_id"), collections.Counter(), {}
        for pair in self.passes:
            for where, way in (pair.sink, 1), (pair.source, -1):
                if where.bids:
                    sums[where.key] += way * pair.amount
                    lots[where.key] = where
        for pair, where in self.words["spend:fee"]:
            if where.bids:
                sums[where.key] -= pair.amount
        for key, put in sums.items():
            lot, left = key[2], put
            taxed, gone = story.reprice(lot, fact, put) or (None, {})
            back = 0 if taxed is None else levied - taxed
            if taxed is None and put > 0:
                waits = list(fact.waiting())
                if not waits and not levied:
                    story.notes["an offer was placed or raised, and nothing says which part of the money is tax, so all of it counts as price"] += 1
                for order, worth, tax in waits or [(name, put - levied, levied)]:
                    worth = min(worth, left)
                    tax = min(tax, left - worth)
                    left -= worth + tax
                    story.offer(lot, order, worth, tax)
                story.offer(lot, order, 0, left)
            elif taxed is None:
                told = [(order, *story.withdrawn(lot, fact, order, amount)) for order, amount in fact.returned()]
                back, kept = (sum(one[at] for one in told) for at in (1, 2)) if told else (story.share(lot, name, -put, True), 0)
                gone = {order: offer for order, _, _, offer in told if any(offer.waits)}
                if kept:
                    self.words["spend:fee"].append((Pair("cr", kept, lots[key], story.at(FEE, "cr", fact, self.pilot), None, None, None), lots[key]))
                    story.veiled[key, "cr"] -= kept
            self.owed(lots[key], gone)
            if lot != "bids:faction":
                story.ahead[key, "cr"] += back
                story.veiled[key, "cr"] -= back

    def owed(self, lot, offers):
        story, worth, tax = self.story, *(sum(offer.waits[at] for offer in offers.values()) for at in (0, 1))
        hidden, rest, left = tax * (lot.lot != "bids:faction"), [], worth + tax
        left -= hidden
        for pair, where in self.words["missing"] if offers else ():
            part = min(left, pair.amount) if (where.key, pair.unit) == (lot.key, "cr") else 0
            left -= part
            rest += [(pair._replace(amount=pair.amount - part), where)] * (pair.amount > part)
        if offers:
            self.words["missing"] = rest
            story.early(lot, "cr", -left)
            story.veiled[lot.key, "cr"] -= hidden
            gap, = story.unknown(self.fact, "missing", [(lot, "cr", worth + tax)], self.dims(), slot="missing/offer")
            prices = {name: old for name, old, _ in self.fact.repriced()}
            story.unpaid.update({order: (offer, gap, prices.get(order)) for order, offer in offers.items()})

    def custody(self):
        story, fact = self.story, self.fact
        taken = self.words.pop("accept", [])
        if taken:
            lot, where = taken[0][0].source.lot, taken[0][1]
            goods = [(pair.unit, pair.amount) for pair, _ in taken]
            story.entrust(fact, lot, where.place, self.partner, goods, {"promised": story.stated(fact, "reward")}, self.dims())
        self.words["missing"] += self.returned(self.words.pop("guest", []), ("shipment", "custody"), f"shipment:{fact.named('shipment_id')}")

    def trades(self):
        party = self.partner
        _, ships = self.split("ship")
        if ships:
            lot, item = self.story.fleet.bought(self.fact), self.story.fleet.item(self.fact.named("class_id"))
            self.put("ship", "buy", {"plant": [{"lot": lot, "item": item}], "by": self.money(ships, -1)}, party=party)
            self.story.lots[lot] = Plant(item)
        self.swapped(party)
        goods, paid = self.split("buy")
        paid += self.prepaid(goods)
        if goods and paid:
            self.put("buy", "buy", {"goods": self.goods(goods, 1), "by": self.money(paid, -1)}, party=party)
        elif goods and self.fact.proven("cost") == 0:
            self.put("gain", "gain", {"how": "given", "goods": self.goods(goods, 1, amount=None)})
        elif goods:
            self.put("buy", "buy", {"goods": self.goods(goods, 1, amount=None)}, party=party)
        elif paid:
            self.unseen(paid, party)
        charge = sum(pair.amount for pair, _ in self.words.pop("charge", []))
        _, ships = self.split("sell:ship")
        if ships:
            self.ship_sold(ships, charge, party)
            charge = 0
        goods, got = self.split("sell")
        self.sold(goods, got, charge, party)
        self.handed(self.words.pop("handed", []), party)

    def prepaid(self, goods):
        paid = []
        for fill in self.fact.fills if goods else ():
            if self.deal in (None, self.story.deal(self.fact, fill)) and (owing := self.story.owing(fill)):
                offer, gap = owing
                amount = min(fill.worth + offer.last(fill.worth), gap.left)
                gap.left -= amount
                where = gap.where.explaining(gap)
                where.role = "gap"
                paid.append((Pair("cr", amount, where, None, None, None, None), where))
        return paid

    def swapped(self, party):
        if self.fact.causes & {ACCEPTED, "trade_complete"} and all(any(pair.unit != "cr" for pair, _ in self.words[word]) for word in MARKET):
            (gone, got), (goods, paid) = map(self.split, MARKET)
            money = {name: self.money(part, way) for name, part, way in (("by", paid, -1), ("back", got, 1)) if part}
            self.put("swap", "buy", {"goods": self.goods(goods, 1), "give": self.goods(gone, -1), **money}, party=party)

    def traded(self, *keys):
        if self.deal and self.deal[1]:
            return self.deal[1][5:], sum(fill.units for fill in self.fact.fills if self.story.deal(self.fact, fill) == self.deal)
        offer = self.story.export.offers.get(self.deal[2]) if self.deal else None
        if offer and offer.gives is not None:
            goods = [(unit[5:], units) for unit, units in (offer.gives + offer.takes).items() if unit != "cr"]
            return goods[0] if len(goods) == 1 else (None, 0)
        item = self.fact.item()
        return item, (self.fact.units(*keys) if item else 0) or 0

    def unseen(self, paid, party):
        story, fact = self.story, self.fact
        fuel, (item, units) = fact.proven("fuel"), self.traded("quantity_filled", "quantity")
        units = int(fuel or units)
        if units > 0:
            pilot, unit = self.pilot, "item:fuel" if fuel else f"item:{item}"
            goods, when = self.spotted("found", unit, {f"tank:{pilot}"} if fuel else {f"hold:{pilot}", f"locker:{self.base}:{pilot}"}, units)
            if not goods:
                where = story.at(f"stock:ship_tank:{pilot}:fuel" if fuel else f"stock:pilot_storage:{pilot}:{self.base}:{item}", unit, fact, pilot)
                story.early(where, unit, units)
                goods = self.goods([(Pair(unit, units, None, where, None, None, None), where)], 1)
            self.put("buy", "buy", {"goods": goods, "by": self.money(paid, -1, when)}, when=when, party=party)
        else:
            now, _ = self.money([part for part in paid if not part[1].gap], -1), self.money([part for part in paid if part[1].gap], -1, fact.at + 1)
            if now:
                to = {"as": "advance", "lot": f"purchase:{fact.id}", "party": party}
                self.put("advance", "pay", {"from": now, "to": [{key: value for key, value in to.items() if value}]})

    def spotted(self, how, unit, places, units):
        for gap in self.story.unsolved(self.fact, how, unit, places, units):
            seen = min(units, gap.left)
            rest, lines = units - seen, [line(unit, seen, gap.where.hold, of=gap.id)]
            gap.left -= seen
            if rest:
                lines.append(line(unit, rest, gap.where.hold))
                self.story.shift(gap.where, unit, rest if how == "found" else -rest)
                self.story.strange(self.fact, "missing" if how == "found" else "found", [(gap.where, unit, rest)], self.dims(), gap.at)
            return lines, gap.at
        return [], None

    def sold(self, goods, got, charge, party):
        fact, lines, when = self.fact, [], None
        need(got or not charge, f"{fact.id}: a fee on a sale that brought nothing")
        if got and not goods:
            item, units = self.traded("quantity_sold", "quantity_filled", "quantity")
            goods, lines, when = self.unshown(f"item:{item}", units, got[0][0]) if units else ([], [], None)
        lines = lines or self.goods(goods, -1) if got else []
        if lines:
            by = self.money(got, 1, when)
            by[0]["amount"] = str(int(by[0]["amount"]) + charge)
            charges = {"charges": [{"as": "fee", "amount": str(charge)}]} if charge else {}
            self.put("sell", "sell", {"goods": lines, "by": by, **charges}, when=when, party=party)
        elif got:
            tills, claims = self.money([part for part in got if not part[1].gap], 1), self.money([part for part in got if part[1].gap], 1, fact.at + 1)
            ends = [(one["amount"], {"account": "asset:cash", "place": one["place"]}) for one in tills]
            ends += [(one["amount"], {"account": "liability:unearned", **{key: one[key] for key in ("lot", "party") if key in one}}) for one in claims]
            ends += [(str(charge), {"account": "expense:fee"})] if charge else []
            moves = [{"unit": "cr", "amount": amount, "from": {"account": "revenue:goods"}, "to": end} for amount, end in ends]
            self.put("sale", "post", {"moves": moves, "note": "The export does not say which goods left"}, party=party)
        elif goods:
            self.words["missing"] += goods

    def unshown(self, unit, units, sale):
        story, item = self.story, unit[5:]
        lines, when = self.spotted("missing", unit, {f"hold:{sale.pilot}", f"asks:{self.base}:{sale.pilot}"}, units)
        if lines:
            return [], lines, when
        accounts = f"stock:pilot_cargo:{sale.pilot}:{item}", f"stock:market_escrow:{sale.pilot}:{self.base}:{item}"
        for account in accounts[::-1 if any(fill.own and fill.order for fill in self.fact.fills) else 1]:
            where = story.at(account, unit, self.fact, sale.pilot)
            has = story.lots[where.lot].holds[unit] if where.lot in story.lots else 0 if where.lot else story.free[where.place, unit]
            if has >= units:
                story.early(where, unit, -units)
                return [(sale._replace(unit=unit, amount=units), where)], [], None
        return [], [], None

    def handed(self, goods, party):
        if not goods:
            return
        rewards = self.words.pop("earn:mission", [])
        if rewards:
            services = [{"as": "mission", "amount": str(sum(pair.amount for pair, _ in rewards))}]
            self.put("sell", "sell", {"goods": self.goods(goods, -1, amount="0"), "services": services, "by": self.money(rewards, 1)}, party=party)
        else:
            self.put("use/goods", "use", {"goods": self.goods(goods, -1), "into": [{"as": "goods"}]}, party=party)

    def gifts(self):
        story, fact = self.story, self.fact
        goods, cash = self.split("given")
        to = self.partner if self.deal else story.outsider(fact.other("target"), fact.at)
        if (goods or cash) and to:
            word = "distributed" if to in story.export.pilots else "aid"
            if goods:
                self.put(word, "use", {"goods": self.goods(goods, -1), "into": [{"as": word}]}, party=to)
            for when, part in self.timed(cash):
                self.put(f"{word}/cash", "spend", {"by": self.money(part, -1, when), "into": [{"as": word}]}, when=when, party=to)
        elif goods or cash:
            data, lot = {"as": "parcel", **({"goods": self.goods(goods, -1)} if goods else {})}, f"gift:{fact.id}"
            self.begun("gift", data, cash, {"as": "escrow", "lot": lot}, lot=lot)
        goods, cash = self.split("received")
        giver = self.partner if self.deal else story.outsider(fact.other("senderId", "sender"), fact.at)
        if giver is None:
            self.words["found"] += goods + cash
            return
        if goods:
            self.put("gain", "gain", {"how": "contributed", "goods": self.goods(goods, 1, amount=None)}, party=giver)
        self.collected("collect", cash, {"as": "contributed", "party": giver}, giver)

    def collected(self, slot, cash, origin, party):
        for when, part in self.timed(cash):
            to = self.money(part, 1, when)
            self.put(slot, "apply" if to[0]["as"] == "gap" else "collect", {"from": [origin], "to": to}, when=when, party=party)

    def drawn(self, pair):
        lots, unit, left = self.story.lots, pair.unit, pair.amount
        named = pair.source.lot
        if pair.source.row["begins"] == "plant":
            kind, pilot = named.split(":")[:2]
            same = [named, *(id for id in lots if id != named and f"{id}:".startswith(f"{kind}:{pilot}:")), f"{kind}:before"]
        else:
            same = [named] if not named.endswith("?") else sorted((id for id in lots if id.startswith(named[:-1])), key=lambda id: lots[id].holds[unit] != left)
        for id in same:
            part = min(left, lots[id].holds[unit]) if id in lots and lots[id].begins == pair.source.row["begins"] else 0
            if part:
                left -= part
                yield pair._replace(amount=part, source=pair.source.into(id))
        if left:
            self.words["found"].append((pair._replace(amount=left), pair.sink))

    def passed(self):
        into, away, moved, passes, self.passes = collections.OrderedDict(), collections.OrderedDict(), collections.OrderedDict(), self.passes, []
        roles = [(pair, {pair.source.role, pair.sink.role}) for pair in passes]
        built = [pair for pair, both in roles if "plant" in both]
        settled = [pair for pair, both in roles if both & {"claim", "gap"} and "plant" not in both]
        rest = [pair for pair, both in roles if not both & {"plant", "claim", "gap"}]
        if built:
            self.build(built)
        for pair in rest:
            if pair.sink.lot and not pair.source.lot:
                into.setdefault(pair.sink.lot, []).append(pair)
            elif not pair.source.lot:
                moved.setdefault(pair.sink.key, []).append(pair)
        for part in into.values():
            held = [(pair.source.place, pair.unit, pair.amount) for pair in part]
            for pair in part:
                self.story.shift(pair.source, pair.unit, -pair.amount)
            self.story.enter(self.fact, part[0].sink, held, self.dims(), party=self.holder(part[0].sink))
        for pair in rest:
            if pair.source.lot:
                need(not pair.sink.lot or pair.sink.lot in self.story.lots, f"{self.fact.id}: from one lot into another that has not begun")
                for one in self.drawn(pair):
                    away.setdefault((one.source.lot, one.sink.key), []).append(one)
        for part in [*moved.values(), *away.values()]:
            self.put("move", "move", {**self.lines(part), "to": part[0].sink.hold})
        for lot in dict.fromkeys(lot for lot, _ in away):
            if self.story.lots[lot].begins not in STAYS and not any(self.story.lots[lot].holds.values()):
                self.put(f"close/{lot}", "close", {}, lot=lot)
        for pair in settled:
            if pair.sink.role == "escrow" and pair.sink.lot not in self.story.lots:
                self.story.enter(self.fact, pair.sink, [], self.dims(), party=self.holder(pair.sink))
            for one in self.drawn(pair) if pair.source.role == "escrow" else [pair]:
                self.settle(one)
                lot = self.story.lots.get(one.source.lot) if one.source.role == "escrow" else None
                if lot and lot.begins not in STAYS and not any(lot.holds.values()):
                    self.put(f"close/{one.source.lot}", "close", {}, lot=one.source.lot)

    def holder(self, sink):
        return sink.row.get("party") or (None if sink.row["begins"] in STAYS else self.partner)

    def lines(self, part):
        data = {}
        for pair in part:
            self.story.shift(pair.source, pair.unit, -pair.amount)
            self.story.shift(pair.sink, pair.unit, pair.amount)
            add(data, pair.unit, line(pair.unit, pair.amount, pair.source.hold))
        return data

    def settle(self, pair):
        need(pair.unit == "cr", f"{self.fact.id}: only money settles a claim or a gap")
        when = self.moment(pair.source) if pair.sink.role == "claim" else self.fact.at
        by, to = self.money([(pair, pair.source)], -1, when), self.money([(pair, pair.sink)], 1, when)
        cash = [pair.source.role in ("cash", "escrow"), pair.sink.role in ("cash", "escrow")]
        kind = {(True, False): "pay", (False, True): "collect", (False, False): "apply"}[tuple(cash)]
        self.put(kind, kind, {"from": by, "to": to}, when=when)

    def build(self, built):
        story, fact = self.story, self.fact
        ins = [pair for pair in built if pair.sink.role == "plant"]
        outs = [pair for pair in built if pair.source.role == "plant"]
        if ins:
            lot = ins[0].sink.lot
            goods = [(pair, pair.source) for pair in ins if pair.unit != "cr"]
            cash = [(pair, pair.source) for pair in ins if pair.unit == "cr"]
            item = fact.named("facility_type") or lot.split(":")[0]
            if lot in story.lots:
                if cash:
                    self.put("spend/plant", "spend", {"by": self.money(cash, -1), "into": [{"to": lot}]})
                if goods:
                    self.put("use/plant", "use", {"goods": self.goods(goods, -1), "into": [{"to": lot}]})
            elif not goods and "spacemolt_facility/buy_listing" in fact.causes:
                self.put("buy/plant", "buy", {"plant": [{"lot": lot, "item": item}], "by": self.money(cash, -1)}, party=self.partner)
            else:
                work = f"build:{lot}"
                self.put("begin", "begin", {"as": "build"}, lot=work)
                if cash:
                    self.put("spend", "spend", {"by": self.money(cash, -1)}, lot=work)
                used = {"used": self.goods(goods, -1)} if goods else {}
                self.put("yield", "yield", {**used, "plant": [{"lot": lot, "item": item}], "final": True}, lot=work)
            story.lots.setdefault(lot, Plant(item, self.base))
        if outs:
            self.dismantle(outs)

    def dismantle(self, outs):
        story, lot = self.story, outs[0].source.lot
        goods = [(pair, pair.sink) for pair in outs if pair.unit != "cr"]
        cash = [(pair, pair.sink) for pair in outs if pair.unit == "cr"]
        lot = lot.replace("?", self.fact.id)
        story.leaves(self.fact, lot, self.fact.named("facility_type") or lot.split(":")[0])
        if goods:
            self.put("gain", "gain", {"how": "salvaged", "goods": self.goods(goods, 1, amount=None)})
        if cash:
            self.put("sell/plant", "sell", {"plant": [{"lot": lot, "amount": str(sum(pair.amount for pair, _ in cash))}], "by": self.money(cash, 1)})
        else:
            self.put(f"close/{lot}", "close", {"into": [{"as": "disposal"}]}, lot=lot)

    def plain(self):
        trips = self.story.trips
        for word in sorted(word for word in self.words if ":" in word):
            party = self.payer(self.words[word])
            goods, cash = self.split(word)
            head, _, tail = word.partition(":")
            basis = next(({"basis": pair.sink.row["basis"]} for pair, _ in goods if pair.sink.row.get("basis")), {})
            if head == "spend" and cash:
                for when, part in self.timed(cash):
                    into = {**trips.bears(self, word, when), "as": tail}
                    self.put(f"spend/{tail}", "spend", {"by": self.money(part, -1, when), "into": [into]}, when=when, party=party)
            elif head == "use" and goods:
                into = {**trips.bears(self, word), "as": tail}
                self.put(f"use/{tail}", "use", {"goods": self.goods(goods, -1), "into": [into], **basis})
            elif head == "earn" and cash:
                for when, part in self.timed(cash):
                    lot = trips.earns(self, sum(pair.amount for pair, _ in part), when)
                    self.put(f"earn/{tail}", "earn", {"services": [{"as": tail}], "by": self.money(part, 1, when)}, when=when, party=party, lot=lot)
            elif head == "gain" and goods:
                rest = trips.brings(self, self.recovered(goods), tail)
                if rest:
                    self.put("gain", "gain", {"how": tail, "goods": self.goods(rest, 1, amount=None)})
            elif head == "lose":
                self.lose(tail, goods, cash)
            elif head == "collect" and cash:
                self.collected(f"collect/{tail}", cash, {"as": tail, "party": PAYERS[tail]}, None)

    def reserves(self):
        for word in [word for word in self.words if word.startswith("hold:")]:
            row = {"begins": "reserve", "party": self.payer(self.words[word])}
            for pair, where in self.words.pop(word):
                held = Cell("escrow", where.account, row, lot=f"{word[5:]}:{self.pilot}")
                self.passes.append(pair._replace(**{"sink" if pair.source is where else "source": held}))
