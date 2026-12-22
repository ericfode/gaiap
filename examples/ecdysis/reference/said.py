"""Hears what answers and messages say and ecdysis does not use: sums that were paid, offers that were accepted, fuel from others."""
import bisect
import collections
import operator

from pairs import NOBODY, Pair, common
from rows import about, centi

TICK = 10_000
MARKET = ("sell", "buy")
SETTLED = PAYOUT, CASUALTY = "collect:recovery:insurance", "lose:casualty"
CAUSED = "revenue:insurance_payout", "expense:casualty_or_disposal"
UNKNOWN = "found", "missing"
OFFERED, ACCEPTED = "spacemolt_transfer/trade_offer", "spacemolt_transfer/trade_accept"
ORDERED, SUPPLIED, CALLED_OFF = "spacemolt_ship/commission_ship", "spacemolt_ship/supply_commission", "spacemolt_ship/cancel_commission"
SUMS = {"pirate_destroyed": ("creditsEarned", "earn:bounty", "revenue:mission_or_bounty"),
        "passenger_arrivals": ("fareCollected", "earn:fare", "revenue:passenger_fare")}
NEWS = {"ship_commission_complete", "drone_destroyed", "base_destroyed"}
HEARD = {*SUMS, "trade_complete", "refueled_by"}
Offer = collections.namedtuple("Offer", "fact by to gives takes toll")
Said = collections.namedtuple("Said", "unit amount word account deal", defaults=[None, None])


def offers(facts):
    made = {}
    for fact in facts:
        with about(fact.id):
            for one in fact.told.get("trade_offer_received", ()):
                made.setdefault(one["tradeId"], Offer(fact, one["offererId"], fact.pilot, None, None, one.get("offerSafePassage")))
            if fact.did(OFFERED) and fact.details.get("trade_id"):
                made[fact.details["trade_id"]] = Offer(
                    fact, fact.pilot, fact.args.get("target"), load(fact.args, "offer"), load(fact.args, "request"), fact.args.get("offer_safe_passage"))
    return made


def load(args, side):
    return +collections.Counter(cr=centi(args.get(f"{side}_credits") or 0)) + units(args.get(f"{side}_items"))


def units(listed):
    held = collections.Counter()
    for one in listed or []:
        held[f"item:{one['item_id']}"] += int(one["quantity"])
    return held


class Hearing:
    def hear(self):
        self.spoken, self.named, self.fares, beside = collections.defaultdict(collections.Counter), collections.Counter(), {}, collections.defaultdict(list)
        self.answered, self.said = {fact.request for fact in self.facts if fact.late}, {}
        for fact in self.facts:
            beside[fact.pilot].append(fact)
            with about(fact.id):
                self.said[fact.id] = list(self.statements(fact))
        for death in dict.fromkeys(self.deaths.values()):
            if death.teller:
                with about(death.teller.id):
                    self.settled(death, self.near(death.teller, beside[death.teller.pilot]))
        for fact in self.facts:
            with about(fact.id):
                for said in self.said[fact.id]:
                    self.place(fact, said, self.near(fact, beside[fact.pilot]))

    @staticmethod
    def near(fact, row):
        at = operator.attrgetter("at")
        return row[bisect.bisect_left(row, fact.at - TICK, key=at):bisect.bisect_right(row, fact.at + TICK, key=at)]

    def settled(self, death, near):
        teller, (paid, cost) = death.teller, death.sums
        known = [one for one in death.facts if one.signs != {"player_died"}]
        rest, late = paid - cost - sum(map(self.seen, known)), sum(self.change(one, SETTLED, True) for one in death.facts)
        own = 0 if teller in known else common(self.seen(teller), rest)
        others = sorted((one for one in near if one.id not in self.deaths and self.seen(one) == rest), key=lambda one: self.closeness(teller, one))
        fits = [*[teller] * (own == rest), *others, *[teller] * (own != 0)][:1] if rest else []
        answered = common(common(late, rest), paid if late > 0 else -cost)
        later = answered - common((own if fits == [teller] else rest * len(fits)) + answered - rest, rest)
        self.named[teller.at, teller.pilot, SETTLED[late < 0]] += abs(late - later)
        self.deaths |= {one.id: death for one in fits}
        last = [*fits, *filter(self.seen, reversed(known)), teller][0]
        self.shared([*(one for one in known if one is not last), last], paid - max(later, 0), cost + min(later, 0), teller)

    def shared(self, shown, paid, cost, teller):
        for one in shown:
            seen, last = self.seen(one), one is shown[-1]
            came, gone = (paid, cost) if last else (common(seen, paid), -common(seen, -cost))
            paid, cost = paid - came, cost - gone
            self.retell(one, came, gone)
            self.rests[one.id] += [teller] * (one is not teller)

    def retell(self, fact, came, gone):
        old = [pair for pair in self.pairs[fact.id] if self.meant_by(fact, pair, SETTLED + UNKNOWN)]
        rest, order = self.change(fact, SETTLED + UNKNOWN) - came + gone, next((pair.order for pair in old), None)
        self.pairs[fact.id] = [pair for pair in self.pairs[fact.id] if pair not in old]
        for amount, word, account in (came, PAYOUT, CAUSED[0]), (-gone, CASUALTY, CAUSED[1]), (rest, UNKNOWN[rest < 0], NOBODY):
            if amount:
                ends = (self.at(account, "cr", fact, fact.pilot), self.wallet(fact))[::1 if amount > 0 else -1]
                self.pairs[fact.id].append(Pair("cr", abs(amount), *ends, order, fact.place, fact.pilot, word=word))

    def seen(self, fact):
        sums, left = self.sums(fact), self.change(fact, SETTLED + UNKNOWN)
        for one in (one for said in self.said[fact.id] for one in said if one.unit == "cr"):
            left -= one.amount - min(self.stands(sums, one), abs(one.amount))
        return left

    def sums(self, fact):
        sums = collections.Counter()
        for pair in self.pairs[fact.id]:
            own, word = self.market(fact, pair)
            sums[pair.unit, word] += pair.amount if own else 0
        return sums

    @staticmethod
    def stands(sums, one):
        return sums[one.unit, one.word] if one.account else 0

    def closeness(self, fact, other):
        return other is not fact, other.request in self.answered, abs(other.at - fact.at), other.order()

    def meant_by(self, fact, pair, words, late=False):
        own, word = self.market(fact, pair)
        return own and word in words and pair.unit == "cr" and ("gap" in (pair.source.role, pair.sink.role)) == late

    def change(self, fact, words, late=False):
        return sum(pair.amount if pair.sink.held else -pair.amount for pair in self.pairs[fact.id] if self.meant_by(fact, pair, words, late))

    def place(self, fact, said, near):
        deal = said[0].deal if said else None
        for other in sorted(near, key=lambda other: self.closeness(fact, other)):
            said = said and self.meet(fact, other, said)
        if deal and deal[2]:
            self.join(deal, [other for other in near if any(pair.deal == deal for pair in self.pairs[other.id])], [fact, self.export.offers[deal[2]].fact])
        if said:
            self.notes["a message states money or goods that the books do not show at that time"] += 1

    def repeated(self, fact, pair):
        word, since, left = self.market(fact, pair)[1], self.export.since(fact), pair.amount
        for (at, pilot, told), amount in sorted(self.named.items()):
            part = min(left, amount) if at >= since and (pilot, told) == (fact.pilot, word) else 0
            self.named[at, pilot, told] -= part
            left -= part
        return pair.amount - left

    def statements(self, fact):
        for name, (key, word, account) in SUMS.items():
            for one in fact.told.get(name, ()):
                if name != "passenger_arrivals" or self.new_fare(fact, one.get(key)):
                    yield self.some(Said("cr", centi(one.get(key) or 0), word, account), Said("cr", centi(one.get("reserveBonus") or 0), "collect:support"))
        yield self.some(Said("cr", fact.total("rescue_reward"), "earn:rescue", "revenue:mission_or_bounty"))
        if fact.did(ORDERED):
            yield self.some(*(Said(unit, -amount, None, f"stock:commission_materials:{unit[5:]}") for unit, amount in units(fact.details.get("materials_supplied")).items()))
        for one in fact.told.get("refueled_by", ()):
            giver = one.get("sourcePlayerId") or one.get("sourceUsername")
            if giver and not self.export.member(giver, fact.at):
                yield self.some(Said("item:fuel", int(one.get("fuel") or 0), "received", None, (giver, None, None)))
        for one in fact.told.get("trade_complete", ()):
            yield self.agreed(fact, one, self.export.offers.get(one["tradeId"]))

    def new_fare(self, fact, fare):
        last = self.fares.get((fact.pilot, fare))
        self.fares[fact.pilot, fare] = fact.at
        return last is None or fact.at - last > TICK

    @staticmethod
    def some(*said):
        return [one for one in said if one.amount]

    def agreed(self, fact, told, offer):
        if told.get("stationId"):
            self.notes["a station was sold, and ecdysis does not book it"] += 1
            return []
        if offer is None or offer.gives is None:
            self.notes["somebody accepted an offer of ours, and no file says what it was"] += 1
            return []
        paid = told.get("paidCredits")
        net = collections.Counter(offer.takes if paid is None else {"cr": centi(paid)})
        net.subtract(offer.gives)
        both = bool(offer.gives and offer.takes)
        return self.some(*(Said(unit, amount, self.meant(offer.to, fact.at, amount > 0, unit == "cr", offer.toll, both), None, (offer.to, None, told["tradeId"]))
                           for unit, amount in sorted(net.items())))

    def meant(self, name, at, came, money, toll, both):
        if not self.export.member(name, at):
            if toll:
                return "earn:passage" if came else "spend:fee:toll"
            if not both:
                return "received" if came else "given"
        return "sell" if came == money else "buy"

    def accepted(self, fact, made):
        id = fact.named("trade_id")
        offer = self.export.offers.get(id) if fact.did(ACCEPTED) else None
        if offer is None:
            return made
        toll, rows = fact.proven("pass_until_tick") is not None, []
        for pair in made:
            _, word = self.market(fact, pair)
            if word in MARKET:
                money = pair.unit == "cr"
                pair = pair._replace(deal=(offer.by, None, id), word=self.meant(offer.by, fact.at, (word == "sell") == money, money, toll, True))
            rows.append(pair)
        return rows

    def meet(self, teller, fact, said):
        sums = self.sums(fact)
        sums.subtract(self.spoken[fact.id])
        shown, whole, rest = [], collections.Counter(), []
        for one in said:
            whole[one.unit, one.amount > 0] += abs(one.amount)
            shown.append((self.stands(sums, one), UNKNOWN[one.amount < 0]))
        if fact is not teller and any(abs(one.amount) != told and whole[one.unit, one.amount > 0] != sums[one.unit, how] for one, (told, how) in zip(said, shown)):
            return said
        for one, (told, how) in zip(said, shown):
            told = min(told, abs(one.amount))
            new = min(sums[one.unit, how], abs(one.amount) - told)
            sums[one.unit, how] -= new
            self.reword(fact, one, new)
            self.spoken[fact.id][one.unit, one.word] += told + new
            self.named[fact.at, fact.pilot, one.word] += new if one.account else 0
            left = abs(one.amount) - told - new
            if new and not (one.deal and one.deal[2]):
                self.rests[fact.id].append(teller)
            if left:
                rest.append(one._replace(amount=left if one.amount > 0 else -left))
        return rest

    def join(self, deal, shown, behind):
        for later in shown[1:]:
            for pair in [pair for pair in self.pairs[later.id] if pair.deal == deal]:
                self.pairs[later.id].remove(pair)
                self.pairs[shown[0].id].append(pair)
                self.travels.append(((pair.sink if pair.sink.held else pair.source).place, pair.unit, shown[0].at, later.at))
        for first in shown[:1]:
            self.rests[first.id] += [*shown[1:], *behind]

    def reword(self, fact, one, left, how=None):
        rows, how = [], how or UNKNOWN[one.amount < 0]
        for pair in self.pairs[fact.id]:
            part = min(left, pair.amount) if pair.unit == one.unit and self.market(fact, pair) == (True, how) else 0
            if part:
                left -= part
                new = pair._replace(amount=part, word=one.word, deal=one.deal)
                rows.append(new._replace(**{"source" if one.amount > 0 else "sink": self.at(one.account, one.unit, fact, pair.pilot)}) if one.account else new)
            rows.append(pair._replace(amount=pair.amount - part))
        self.pairs[fact.id] = [pair for pair in rows if pair.amount]
