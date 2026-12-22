"""Gathers what a trip costs in one lot until its goods land, and gives the goods that cost."""
import collections

from export import SCRAPPED, Fact
from pairs import line
from rows import need

WON = ("gain:mined", "gain:looted", "gain:salvaged")
COSTS = ("use:fuel", "use:supplies", "use:supplies:ammo", "spend:fee:toll", "spend:labor:crew")


class Trip:
    def __init__(self, pilot, order, whole, won=False):
        self.pilot, self.order, self.whole, self.won = pilot, order, whole, won
        self.facts, self.spots, self.costs, self.ends = [], set(), False, None
        self.lot, self.goods, self.finds, self.earned = None, collections.OrderedDict(), [], 0


class Trips:
    def __init__(self, story):
        self.story, self.on, self.wins, self.lands, self.bring = story, {}, {}, collections.defaultdict(list), set()
        facts = {fact.id: fact for fact in (*story.export.turns, *story.facts)}
        self.running = {}
        for fact in sorted(facts.values(), key=Fact.order):
            self.follow(fact)
        for trip in self.running.values():
            self.settle(trip)
        for id in {id for id, _ in self.lands} - set(story.pairs):
            story.pairs[id] = []
            story.facts.append(facts[id])
        story.facts.sort(key=Fact.order)

    def follow(self, fact):
        own, left = fact.event if fact.event.get("event_id") == fact.id else {}, self.left(fact)
        pilot, order, kind = (own.get(name) for name in ("pilot_id", "order_id", "kind"))
        for other, trip in self.running.items():
            if trip.spots & left:
                self.running[other] = self.settle(trip, fact)
        trip = self.running.get(pilot)
        if trip and (kind == "released" or order not in (None, trip.order)):
            self.settle(self.running.pop(pilot), fact)
        if pilot and order and kind != "released":
            trip = self.running.setdefault(pilot, Trip(pilot, order, kind == "assigned" or pilot in self.story.export.joined))
            self.gather(trip, fact, left)
            if kind == "cycle_marked":
                self.running[pilot] = self.settle(trip, fact, after=True, over=True)

    def left(self, fact):
        gone = {(pair.source.place, pair.unit) for pair in filter(None, self.story.pairs.get(fact.id, ())) if not pair.source.lot}
        return gone | {(where.place, unit) for where, unit, amount, *_ in self.story.gifts.get(fact.id, ()) if amount < 0}

    def gather(self, trip, fact, left):
        made = [pair for pair in self.story.pairs.get(fact.id, ()) if pair]
        only = self.story.only(made)
        trip.facts.append(fact)
        for pair in made:
            word, spot = self.story.market(fact, pair)[1], (pair.sink.place, pair.unit)
            if (pair.order or only) != trip.order or "gap" in (pair.source.role, pair.sink.role):
                continue
            trip.costs |= word in COSTS
            if word in WON and spot not in left and not fact.did(SCRAPPED):
                self.wins.setdefault(fact.id, set()).add(spot)
                trip.spots.add(spot)

    def settle(self, trip, fact=None, after=False, over=False):
        key, won = (trip.pilot, trip.order), trip.won or bool(trip.spots)
        if trip.whole and trip.costs and (trip.spots or key in self.bring):
            self.on |= {(one.id, trip.order): trip for one in trip.facts}
            if fact:
                trip.ends = fact
                self.lands[fact.id, after].append(trip)
        (self.bring.add if won else self.bring.discard)(key)
        return Trip(*key, True, won and not over)

    def joined(self, scene, when=None):
        trip = self.on.get((scene.fact.id, scene.order))
        if trip is None or when not in (None, scene.fact.at):
            return None
        if trip.lot is None:
            trip.lot = f"trip:{scene.fact.id}"
            scene.put("trip", "begin", {"as": "run"}, lot=trip.lot)
        return trip

    def bears(self, scene, word, when=None):
        trip = self.joined(scene, when) if word in COSTS else None
        return {"to": trip.lot} if trip else {}

    def earns(self, scene, amount, when):
        trip = self.joined(scene, when)
        if trip:
            trip.earned += amount
        return trip and trip.lot

    def brings(self, scene, goods, how):
        trip, spots, rest = self.on.get((scene.fact.id, scene.order)), self.wins.get(scene.fact.id, ()), []
        for pair, where in goods:
            spot = where.place, pair.unit
            if trip is None or spot not in spots:
                rest.append((pair, where))
                continue
            trip.goods[(*spot, how)] = where, trip.goods.get((*spot, how), (where, 0))[1] + pair.amount
            trip.finds.append(scene.fact)
            self.story.travels.append((*spot, scene.fact.at, trip.ends.at if trip.ends else self.story.export.end + 1))
        return rest

    def land(self, fact, after):
        for trip in self.lands.get((fact.id, after), ()):
            need(trip.lot, f"{fact.id}: a trip of {trip.pilot} ends, and nobody saw it begin")
            dims = {"lot": trip.lot, "purpose": trip.order, "actor": trip.pilot}
            kind = {"as": "kind", **({"weight": str(trip.earned)} if trip.goods else {})}
            if trip.goods:
                goods = [line(unit, amount, where.hold, how=how) for (_, unit, how), (where, amount) in trip.goods.items()]
                self.story.put(fact, "land", "yield", {"goods": goods, **({"into": [kind]} if trip.earned else {}), "final": True}, dims, trip.finds)
            else:
                self.story.put(fact, "land", "close", {"into": [kind]}, dims)
            self.story.hears = max(one.received for one in (fact, *trip.finds))
            for (_, unit, _), (where, amount) in trip.goods.items():
                self.story.shift(where, unit, amount)

    def waiting(self):
        trips = {trip.lot: trip for trip in self.on.values() if trip.goods and not trip.ends}
        return [{"lot": lot, "place": place, "unit": unit, "amount": str(amount)}
                for lot, trip in sorted(trips.items()) for (place, unit, _), (_, amount) in trip.goods.items()]
