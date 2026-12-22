"""Keeps what every pilot flies, where the other ships are parked, which policy covers each, and what a wreck of ours still holds."""
import collections

from export import BLOWN, BOARDED, BOUGHT, DAY, HOUR, SCRAPPED, SOLD
from pairs import line
from rows import centi


class Policy:
    def __init__(self, fact, lot, days, cost):
        self.fact, self.lot, self.days, self.cost, self.worn = fact, lot, days, cost, 0

    def left(self):
        return self.cost - (self.days // 2 + self.worn * self.cost) // self.days


class Death:
    def __init__(self):
        self.facts, self.signs, self.died, self.teller, self.later, self.parts, self.lost = [], set(), {}, None, 0, {}, []

    def covers(self, fact):
        wreck, signs, cause = self.died.get("wreckId"), self.signs | fact.signs, fact.died.get("cause") or self.died.get("cause")
        if wreck and wreck == fact.died.get("wreckId"):
            return True
        if not (self.signs and fact.signs) or self.signs & fact.signs or fact.at - self.facts[0].at >= HOUR:
            return False
        if BLOWN in signs and cause not in (None, "self_destruct"):
            return False
        return BLOWN not in fact.signs or fact.since <= self.facts[0].at

    def learns(self, fact):
        self.facts.append(fact)
        self.signs |= fact.signs
        self.died |= fact.died
        self.teller = self.teller or (fact if "player_died" in fact.seen else None)

    @property
    def cause(self):
        return self.died.get("cause") or ("self_destruct" if BLOWN in self.signs else None)

    @property
    def sums(self):
        paid, *costs = (centi(self.died.get(key) or 0) for key in ("insurancePayout", "cloneCost", "selfDestructFee"))
        return paid - max(self.later, 0), sum(costs) - max(-self.later, 0)


def deaths(facts):
    told, last = {}, {}
    for fact in facts:
        if fact.sunk:
            if fact.pilot not in last or not last[fact.pilot].covers(fact):
                last[fact.pilot] = Death()
            told[fact.id] = last[fact.pilot]
            told[fact.id].learns(fact)
    return told


class Fleet:
    def __init__(self, story):
        self.story, self.flown, self.sunk = story, {}, collections.defaultdict(list)
        self.berths, self.parked, self.policies, self.wrecks, self.gone = {}, {}, {}, {}, set()

    def board(self, fact):
        left = self.flown.get(fact.pilot)
        if any(map(fact.did, BOARDED)):
            stored = fact.named("stored_ship_id", "old_ship_id")
            if stored:
                self.berths[stored], self.parked[stored] = left, fact.place
            ship = fact.named("active_ship_id", "ship_id", "id") or fact.id
            if fact.did(BOUGHT):
                self.berths[ship] = self.again(fact, ship)
            self.flown[fact.pilot] = self.berths.get(ship, ship)
        if fact.did(SCRAPPED) or fact.did(SOLD):
            gone = self.known(self.named(fact))
            self.end(fact, (fact.pilot, gone))
            if self.flown.get(fact.pilot) == gone:
                self.flown[fact.pilot] = fact.id
        named = fact.args.get("ship_id")
        return left, self.known(named) if named else self.flown.get(fact.pilot)

    def again(self, fact, ship):
        lots, ended = self.story.lots, self.story.ended
        for lot in sorted({f"ship:{ship}", f"ship:{self.known(ship)}"} & {*lots}):
            aboard = [line(unit, units, {"lot": rack}) for rack, one in lots.items() if rack.startswith("fitted:") and rack.endswith(lot[4:]) for unit, units in sorted((+one.holds).items())]
            self.story.put(fact, "gone", "gap", {"how": "missing", "goods": [{"item": lots[lot].item, "units": "1", "lot": lot}, *aboard]}, {"place": fact.place})
            ended[lot] = lots.pop(lot).item
        return f"{ship}:{fact.id}" if f"ship:{ship}" in ended else ship

    def bought(self, fact):
        return f"ship:{self.known(fact.named('ship_id') or fact.id)}"

    @staticmethod
    def named(fact):
        return fact.named("scrapped_ship_id", "ship_id", "id")

    def known(self, ship):
        return self.berths.get(ship, ship)

    @staticmethod
    def rack(pilot, ship):
        return ":".join(filter(None, ("fitted", pilot, ship)))

    @staticmethod
    def fitted(where, ship):
        return where.into(f"{where.lot}:{ship}") if ship and (where.lot or "").startswith("fitted:") else where

    def insured(self, fact):
        return (fact.pilot, self.flown.get(fact.pilot)) in self.policies

    def insure(self, fact, lot, days, paid):
        ship = fact.pilot, self.flown.get(fact.pilot)
        old, new = self.policies.get(ship), Policy(fact, lot, days, paid)
        self.policies[ship] = new
        if old and self.wear(old, fact.at):
            left, refund = old.left(), fact.proven("refunded")
            back = left if refund is None else min(left, centi(refund))
            new.cost += back
            into = [{"to": lot, "amount": str(back)}] * (back > 0) + [{"as": "premium", "amount": str(left - back)}] * (left > back)
            self.story.put(fact, f"close/{old.lot}", "close", {"into": into} if into else {}, {"lot": old.lot})

    def sink(self, fact):
        self.end(fact, (fact.pilot, self.flown.get(fact.pilot)))
        self.sunk[fact.pilot].append(fact)
        self.flown[fact.pilot] = f"after-{len(self.sunk[fact.pilot])}"

    def leaves(self, fact, ship, name=None, item=None):
        given = next((one for number, one in enumerate(self.sunk[fact.pilot], 1) if ship == f"after-{number}"), None)
        known = [f"ship:{one}" for one in (name, None if given else ship) if one]
        lot = next((one for one in known if one in self.story.lots), known[0] if known else ":".join(filter(None, ("ship", fact.pilot, ship))))
        self.story.leaves(fact, lot, self.item(item), given, fact.pilot)
        return lot

    def item(self, name):
        return self.story.export.spelled(name) if name else "ship"

    def end(self, fact, ship):
        policy = self.policies.pop(ship, None)
        if policy and self.wear(policy, fact.at):
            into = {"into": [{"as": "premium"}]} if policy.left() else {}
            self.story.put(fact, f"close/{policy.lot}", "close", into, {"lot": policy.lot})

    def expire(self, until):
        for policy in self.policies.values():
            self.wear(policy, until)

    def wear(self, policy, until):
        fact, at, clocks = policy.fact, {"lot": policy.lot}, {}
        while policy.worn < policy.days and fact.at + (policy.worn + 1) * DAY <= until:
            policy.worn += 1
            clocks = dict.fromkeys(("effective", "observed"), fact.at + policy.worn * DAY)
            self.story.put(fact, f"day/{policy.worn}", "wear", {"units": "1", "into": [{"as": "premium"}]}, at, **clocks)
        if policy.worn == policy.days:
            self.story.put(fact, f"close/{policy.lot}", "close", {}, at, **clocks)
        return policy.worn < policy.days
