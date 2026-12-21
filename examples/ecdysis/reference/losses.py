"""Tells what a lost ship cost, what came back from its wreck, and what became of goods that a mission handed out."""
import collections

from export import centi
from fleet import Wreck
from pairs import Pair, line

FLOOR = 10_000
CAUSES = ("combat", "police", "pirate", "wildlife", "self_destruct", "hazard")
PAYOUT, GRANT, CASUALTY = "collect:recovery:insurance", "collect:grant", "lose:casualty"


class Losses:
    def insure(self):
        _, paid = self.split("insure")
        if paid:
            lot, days = f"policy:{self.fact.id}", paid[0][0].sink.row["days"]
            life = {"in": "days", "units": str(days)}
            self.put("insure", "begin", {"as": "prepaid", "cash": self.cash(paid), "life": life}, lot=lot, party=self.payer(paid))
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

    def died(self, key):
        return (self.fact.seen.get("player_died") or {}).get(key)

    def paid_out(self):
        story, fact = self.story, self.fact
        wallet = story.at(f"asset:pilot_wallet:{fact.pilot}", "cr", fact, fact.pilot)
        wallet.root = f"{fact.id}:loss"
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
        if cash:
            data["cash"] = self.cash(cash)
        if len(data) > 1:
            where = {"place": self.died("wreckPoiId") or self.died("wreckSystemId") or self.base} if sunk else {}
            id = self.put(f"lose/{cause}", "lose", data, **where)
            if sunk and self.died("wreckId"):
                story.fleet.wrecks[self.died("wreckId")] = Wreck(id, ours)

    def aboard(self):
        story, pilot = self.story, self.fact.pilot
        bay, fitted = f"bay:{pilot}", ":".join(filter(None, ("fitted", pilot, story.fleet.flown.get(pilot))))
        for unit, amount in sorted((unit, amount) for (place, unit), amount in story.free.items() if place == bay and amount > 0):
            story.free[bay, unit] = 0
            yield unit, amount, {"place": bay}
        holds = story.lots[fitted].holds if fitted in story.lots else {}
        for unit, amount in sorted(holds.items()):
            if amount > 0:
                holds[unit] = 0
                yield unit, amount, {"lot": fitted}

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
