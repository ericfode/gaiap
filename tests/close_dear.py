"""The second close on what a friend sold above the independent price and what is still held"""

import collections
import functools

from close_deals import Favoring, upto
from close_reference import followed, good, is_contract, is_equipment, line_at, berth, of, on_shelf, share, sort_key, word


def in_parts(amount, weights):
    whole, came, told = sum(weights), 0, 0
    for weight in weights:
        came += weight
        total = upto(amount, came, whole)
        yield total - told
        told = total


class Dearly:
    @functools.lru_cache(None)
    def dears(self):
        gifts, sellers = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
        for b in self.purchases(self.now):
            if b.kind in ("related", "unknown") and b.units > 0 and b.paid > 0:
                compared = share(b.paid, b.priced, b.units)
                above = max(0, compared - b.fair) + (b.paid - compared if b.kind == "related" else 0)
                for (e, i, units), part in zip(b.arrivals, in_parts(above, [units for _, _, units in b.arrivals])):
                    if above:
                        gifts[e.id, i][b.party, b.item] += part
                        sellers[b.party, b.item][e] += units
        rows = []
        for thing, bag in sorted(self.still_held(gifts).items(), key=lambda x: (line_at(x[0][0]), x[0])) if gifts else ():
            sums = collections.Counter()
            for (party, _), amount in bag.items():
                sums[party] += amount
            cells, written, most = self.may_go(thing, sum(sums.values()))
            for party, part in zip(sorted(sums), in_parts(most, [sums[party] for party in sorted(sums)])):
                trail = collections.Counter()
                for key in bag:
                    trail.update(sellers[key] if key[0] == party else {})
                rows.append({"party": party, "thing": thing, "cells": cells, "above": sums[party], "written": written, "open": part, "trail": sorted(trail.items(), key=lambda x: x[0].key())})
        return sorted(rows, key=lambda row: row["party"])

    def still_held(self, gifts):
        trace, out = Favoring(self, self.now, gifts), collections.defaultdict(collections.Counter)
        trace.run()
        for home, (units, bag) in trace.shelf.items():
            if type(home) is tuple and units > 0:
                unit, place, lot, busy = home[:4]
                item = good(unit)[0]
                thing = {"held:job": ("work-in-progress", "", "", lot), "held:service": ("plant", item, "" if lot else place, lot)}.get(busy) or ("stock", *self.pool_of(self.now, item, place, lot))
                out[thing].update(bag)
        open_lots = {c.lot for c in self.book.cells if is_contract(c) and self.now.last[c]}
        for lot, waits in trace.pots.items():
            for _, units, bag, _ in waits if lot in open_lots else ():
                if units > 0:
                    out["work-in-progress", "", "", lot].update(bag)
        return {thing: {key: amount for key, amount in bag.items() if amount > 0} for thing, bag in out.items() if any(amount > 0 for amount in bag.values())}

    def may_go(self, thing, above):
        line, item, place, lot = thing
        now = self.now
        over = lambda cost, written: max(0, min(above - written, cost))
        if line == "work-in-progress":
            job = next((j for j in self.works() if j["lot"] == lot), None)
            cells = [c for c in sorted(self.book.cells, key=sort_key) if of(c).line == line and c.lot == lot]
            if not job:
                return cells, 0, 0
            most, least = over(job["cost"], job["written"]), job["least"]
            return cells, job["written"], most if not job["products"] else share(most, least["sold-units"], least["units"]) if least else 0
        if line == "plant":
            mine = [c for c in sorted(self.book.cells, key=sort_key) if (is_equipment(c) or of(c).code == "held:service") and berth(c) == (item, place, lot)]
            cells, written = [c for c in mine if of(c).line == "plant"], self.plant_written()[item, place, lot]
            sale = any(now.last[c] and self.usage(item, c.place) == "sale" for c in mine)
            return cells, written, 0 if sale else over(sum(now.last[c] for c in cells), written)
        mine = [c for (name, spot), own in sorted(self.piles().items()) for c in own if name == item and self.pool_of(now, item, spot, c.lot) == (item, place, lot)]
        mine.sort(key=sort_key)
        cells, held = [c for c in mine if of(c).line == "stock"], [c for c in mine if on_shelf(c)]
        written, scopes = -sum(now.last[c] for c in cells if of(c).contra), collections.Counter()
        for c, part in zip(held, in_parts(over(sum(now.last[c] for c in cells), written), [max(0, now.last[c]) for c in held])):
            scopes[self.scope(item, c.place)] += part
        uses = {scope: d for scope, d in self.depots().items()}
        needed = lambda d: min(d["units"], max(0, d["used"]))
        return cells, written, sum(share(part, needed(uses[scope]), uses[scope]["units"]) for scope, part in scopes.items() if scope)

    def dear(self):
        return [{"party": word(row["party"]), "kind": self.kind_of(row["party"]), **{k: word(v) for k, v in zip(("line", "item", "place", "lot"), row["thing"])}, **{k: str(row[k]) for k in ("above", "written", "open")}, **followed(row["trail"])}
                for row in self.dears()]
