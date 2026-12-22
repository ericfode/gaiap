"""Tells what a ship cost that was lost, sold or scrapped, what came back, and what became of goods that a mission handed out."""
import collections

from export import REFITTED, SCRAPPED
from fleet import Wreck
from pairs import Cell, Pair, line
from rows import centi

FLOOR = 10_000
CAUSES = ("combat", "police", "pirate", "wildlife", "self_destruct", "hazard")
PAYOUT, GRANT, CASUALTY = "collect:recovery:insurance", "collect:grant", "lose:casualty"


class Losses:
    def insure(self):
        _, paid = self.split("insure")
        if paid:
            lot, days = f"policy:{self.fact.id}", paid[0][0].sink.row["days"]
            party, life = self.payer(paid), {"in": "days", "units": str(days)}
            self.begun("insure", {"as": "prepaid", "life": life}, paid, {"as": "advance", "lot": lot, "party": party}, lot=lot, party=party)
            self.story.fleet.insure(self.fact, lot, days, sum(pair.amount for pair, _ in paid))

    def casualty(self):
        if not self.fact.sunk:
            return
        self.paid_out()
        goods, cash = self.split(CASUALTY)
        if self.fact.sunk == "capture":
            goods += [part for part in self.words["missing"] if part[0].unit != "cr"]
            self.words["missing"] = [part for part in self.words["missing"] if part[0].unit == "cr"]
        self.lose(self.died("cause") if self.died("cause") in CAUSES else self.fact.sunk, goods, cash, True)
        self.story.fleet.sink(self.fact)

    def shot_down(self):
        story = self.story
        for one in self.fact.told.get("drone_destroyed", ()) if self.lead else ():
            pilot, lot = story.export.pilots.get(one.get("ownerId") or self.pilot), None
            if one["droneId"] in story.fleet.gone or not pilot:
                continue
            story.fleet.gone.add(one["droneId"])
            lot = story.lots.get(f"drones:{pilot}")
            flying = sorted(unit for unit, units in lot.holds.items() if units) if lot else []
            unit = next((unit for unit in flying if unit == f"item:{one.get('droneType')}" or len(flying) == 1), None)
            if unit:
                lot.holds[unit] -= 1
                self.put(f"lose/{one['droneId']}", "lose", {"cause": "combat", "goods": [line(unit, 1, {"lot": f"drones:{pilot}"})]}, actor=pilot)
            else:
                story.notes["a drone was lost, and nobody says which one it was"] += 1

    def razed(self):
        story = self.story
        for base in dict.fromkeys(one.get("baseId") for one in self.fact.told.get("base_destroyed", ()) if self.lead):
            plant = [{"lot": id} for id, lot in story.lots.items() if id == f"station:{base}" or id.startswith("facility:") and lot.place == base]
            goods = [line(unit, units, {"place": place}) for (place, unit), units in sorted(story.free.items()) if place in (base, f"bunker:{base}") and units > 0]
            if plant or goods:
                self.put(f"lose/{base}", "lose", {"cause": "combat", **({"goods": goods} if goods else {}), **({"plant": plant} if plant else {})}, place=base)
            for one in plant:
                del story.lots[one["lot"]]
            for one in goods:
                story.free[one["place"], f"item:{one['item']}"] = 0

    def died(self, key):
        return (self.fact.seen.get("player_died") or {}).get(key)

    def paid_out(self):
        story, fact = self.story, self.fact
        if any(where.gap for word in (PAYOUT, CASUALTY) for _, where in self.words[word]):
            return
        wallet = story.at(f"asset:pilot_wallet:{fact.pilot}", "cr", fact, fact.pilot)
        net = self.taken(PAYOUT) - self.taken(CASUALTY)
        topped = story.free[wallet.place, "cr"] + net == FLOOR
        if "player_died" in fact.seen:
            paid, cost = centi(self.died("insurancePayout") or 0), centi(self.died("cloneCost") or 0) + centi(self.died("selfDestructFee") or 0)
        else:
            paid, cost = 0 if topped and not story.fleet.insured(fact) else max(net, 0), max(-net, 0)
        rest = net - paid + cost
        for word, amount in ((PAYOUT, paid), (GRANT if topped else "found", rest), (CASUALTY, cost), ("missing", -rest)):
            if amount > 0:
                self.words[word].append((Pair("cr", amount, wallet, wallet, self.order, self.base, fact.pilot), wallet))

    def taken(self, word):
        parts = self.words[word]
        self.words[word] = [part for part in parts if part[0].unit != "cr"]
        return sum(pair.amount for pair, _ in parts if pair.unit == "cr")

    def lose(self, cause, goods, cash, sunk=False):
        story, data, lines, ours = self.story, {"cause": cause}, [], collections.Counter()
        for pair, where in goods:
            own = min(pair.amount, max(story.free[where.place, pair.unit], 0)) if where.role == "goods" and not where.lot else pair.amount
            left = pair.amount - own
            for id, lot in story.lots.items():
                part = min(left, lot.holds[pair.unit]) if lot.begins == "custody" and lot.place == where.place else 0
                if part:
                    lot.holds[pair.unit] -= part
                    left -= part
                    story.notes["goods of others were lost, and nobody says what we owe for them"] += 1
                    lines.append(line(pair.unit, part, {"lot": id}))
            if own + left:
                lines += self.goods([(pair._replace(amount=own + left), where)], -1)
                ours[pair.unit] += own + left
        if sunk:
            for unit, amount, hold in self.aboard():
                lines.append(line(unit, amount, hold))
                ours[unit] += amount
            ship = f"ship:{story.fleet.flown.get(self.fact.pilot)}"
            if story.lots.pop(ship, None):
                data["plant"] = [{"lot": ship}]
            else:
                story.notes["a ship was lost, and nobody says whether it is one that we bought"] += 1
        if lines:
            data["goods"] = lines
        data |= self.cash([part for part in cash if not part[1].gap])
        for when, part in self.timed([part for part in cash if part[1].gap]):
            self.put("spend/loss", "spend", {"by": self.money(part, -1, when), "into": [{"as": f"loss:{cause}"}]}, when=when)
        if len(data) > 1:
            where = {"place": self.died("wreckPoiId") or self.died("wreckSystemId") or self.base} if sunk else {}
            id = self.put(f"lose/{cause}", "lose", data, **where)
            if sunk and self.died("wreckId"):
                story.fleet.wrecks[self.died("wreckId")] = Wreck(id, ours)

    def aboard(self):
        story, pilot = self.story, self.fact.pilot
        bay, (fitted, holds) = f"bay:{pilot}", self.rack(story.fleet.flown.get(pilot))
        for unit, amount in sorted((unit, amount) for (place, unit), amount in story.free.items() if place == bay and amount > 0):
            story.free[bay, unit] = 0
            yield unit, amount, {"place": bay}
        for unit, amount in sorted(holds.items()):
            if amount > 0:
                holds[unit] = 0
                yield unit, amount, {"lot": fitted}

    def rack(self, ship):
        lot = self.story.fleet.rack(self.fact.pilot, ship)
        return lot, self.story.lots[lot].holds if lot in self.story.lots else collections.Counter()

    def ship_sold(self, got, charge, party):
        fleet, lots = self.story.fleet, self.story.lots
        ship = fleet.named(self.fact)
        lot, (rack, holds) = f"ship:{ship}", self.rack(fleet.known(ship))
        aboard = [line(unit, units, {"lot": rack}) for unit, units in sorted((+holds).items())]
        by = self.money(got, 1)
        by[0]["amount"] = total = str(int(by[0]["amount"]) + charge)
        if lot in lots or aboard:
            if lot in lots and aboard:
                self.put("join", "move", {"goods": aboard, "to": {"lot": lot}})
            charges = {"charges": [{"as": "fee", "amount": str(charge)}]} if charge else {}
            self.put("sell/ship", "sell", {"plant": [{"lot": lot if lot in lots else rack, "amount": total}], "by": by, **charges}, party=party)
            lots.pop(lot, None), lots.pop(rack, None)
        else:
            self.put("collect/ship", "collect", {"from": [{"as": "gain:ship"}], "to": by}, party=party)
            if charge:
                self.put("spend/fee", "spend", {"by": [{**by[0], "amount": str(charge)}], "into": [{"as": "fee"}]}, party=party)

    def stored(self, unit, units, base):
        where = self.story.at(f"stock:pilot_storage:{self.fact.pilot}:{base}:{unit[5:]}", unit, self.fact, self.fact.pilot)
        self.story.early(where, unit, units)
        return unit, units, where

    def unfit(self, rack, holds, parts):
        rest = []
        for unit, units, where in parts:
            part = min(units, holds[unit])
            if part:
                holds[unit] -= part
                self.story.shift(where, unit, part)
                self.put("unfit", "move", {"goods": [line(unit, part, {"lot": rack})], "to": where.hold})
            if units > part:
                rest.append((Pair(unit, units - part, where, where, self.order, self.base, self.fact.pilot), where))
        return rest

    def refitted(self):
        if self.fact.did(REFITTED) and int(self.fact.proven("modules_returned") or 0):
            rack, holds = self.rack(self.story.fleet.flown.get(self.fact.pilot))
            self.unfit(rack, holds, [self.stored(unit, units, self.fact.place) for unit, units in sorted((+holds).items())])

    def scrapped(self):
        fact, story = self.fact, self.story
        if not fact.did(SCRAPPED):
            return
        ship, listed = story.fleet.named(fact), fact.proven("modules_to_storage")
        rack, holds = self.rack(story.fleet.known(ship))
        back = collections.Counter(f"item:{one['module_type']}" for one in listed or [])
        for one in fact.proven("cargo_to_storage") or []:
            back[f"item:{one['item_id']}"] += int(one["quantity"])
        seen = [(pair.unit, pair.amount, where) for pair, where in self.words.pop("gain:salvaged", [])]
        for unit, units, _ in seen:
            back[unit] -= min(units, back[unit])
        base = story.fleet.parked.get(ship)
        parts = [*seen, *(self.stored(unit, units, base) for unit, units in sorted((+back).items()) if base)]
        self.words["gain:salvaged"] = self.unfit(rack, holds, parts)
        nowhere = Cell("goods", rack, {}, "elsewhere")
        astray = [(unit, units if listed is None else min(units, back[unit]), nowhere) for unit, units in sorted((+holds).items()) if listed is None or not base]
        self.unfit(rack, holds, astray)
        story.strange(fact, "missing", [(where, unit, units) for unit, units, where in astray], self.dims())
        for lot, left in (rack, any(holds.values())), (f"ship:{ship}", True):
            if story.lots.pop(lot, None) and left:
                self.put(f"close/{lot}", "close", {"into": [{"as": "disposal"}]}, lot=lot)

    def recovered(self, goods):
        wreck = self.story.fleet.wrecks.get(self.fact.args.get("id") or self.fact.named("wreck_id"))
        lines, rest = [], []
        for pair, where in goods:
            part = min(pair.amount, wreck.left[pair.unit]) if wreck else 0
            if part:
                wreck.left[pair.unit] -= part
                lines += self.goods([(pair._replace(amount=part), where)], 1, of=wreck.id)
            if pair.amount > part:
                rest.append((pair._replace(amount=pair.amount - part), where))
        if lines:
            self.put("recover", "gain", {"how": "recovered", "goods": lines})
        return rest

    def entrusted(self):
        story, fact, taken = self.story, self.fact, self.words.pop("entrust", [])
        if taken:
            lot, number = f"entrusted:{fact.named('mission_id') or fact.id}", 2
            while lot in story.lots:
                lot, number = f"entrusted:{fact.id}/{number}", number + 1
            goods = [(pair.unit, pair.amount) for pair, _ in taken]
            story.entrust(fact, lot, taken[0][1].place, None, goods, {"exposed": story.stated(fact, "replacement_cost")}, self.dims())
        named = f"entrusted:{fact.named('mission_id', 'id')}"
        for word, rest in (("handed", "handed"), ("forfeit", "lose:forfeit")):
            left = self.returned(self.words.pop(word, []), ("entrusted",), named)
            if left:
                self.words[rest] += left

    def returned(self, parts, kinds, named):
        story, rest = self.story, []
        for pair, where in parts:
            left = pair.amount
            lots = [(id, lot) for id, lot in story.lots.items() if lot.begins == "custody" and id.split(":")[0] in kinds]
            for id, lot in sorted(lots, key=lambda one: (one[0] != named, one[1].place != where.place)):
                part = min(left, lot.holds[pair.unit])
                if part:
                    lot.holds[pair.unit] -= part
                    left -= part
                    if any(lot.holds.values()):
                        self.put(f"hand/{id}", "move", {"goods": [line(pair.unit, part, {"lot": id})]})
                    else:
                        self.put(f"close/{id}", "close", {}, lot=id)
            if left:
                rest.append((pair._replace(amount=left), where))
        return rest
