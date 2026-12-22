"""Keeps what every pilot flies, where the other ships are parked, which policy covers each, and what a wreck of ours still holds."""
import collections

from export import BOARDED, SCRAPPED, SOLD
from rows import centi

DAY = 86_400_000
UNFITTED = "spacemolt/uninstall_mod"


class Policy:
    def __init__(self, fact, lot, days, cost):
        self.fact, self.lot, self.days, self.cost, self.worn = fact, lot, days, cost, 0

    def left(self):
        return self.cost - (self.days // 2 + self.worn * self.cost) // self.days


class Wreck:
    def __init__(self, id, left):
        self.id, self.left = id, left


class Fleet:
    def __init__(self, story):
        self.story, self.flown, self.losses = story, {}, collections.Counter()
        self.berths, self.parked, self.policies, self.wrecks = {}, {}, {}, {}

    def board(self, fact):
        left = self.flown.get(fact.pilot)
        if any(map(fact.did, BOARDED)):
            stored = fact.named("stored_ship_id", "old_ship_id")
            if stored:
                self.berths[stored], self.parked[stored] = left, fact.place
            ship = fact.named("active_ship_id", "ship_id", "id")
            self.flown[fact.pilot] = self.berths.get(ship, ship)
        if fact.did(SCRAPPED) or fact.did(SOLD):
            self.end(fact, (fact.pilot, self.known(self.named(fact))))
        named = fact.args.get("ship_id") if UNFITTED in fact.causes else None
        return left, self.known(named) if named else self.flown.get(fact.pilot)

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
        self.losses[fact.pilot] += 1
        self.flown[fact.pilot] = f"after-{self.losses[fact.pilot]}"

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
