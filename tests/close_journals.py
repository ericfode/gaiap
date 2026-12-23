"""Random journals and policies for gaiap close, in the notation of examples/close/make.py: python3 tests/close_journals.py SEED prints one pair."""

import importlib.util
import json
from pathlib import Path
import random
import sys

SPEC = importlib.util.spec_from_file_location("close_examples", Path(__file__).resolve().parents[1] / "examples" / "close" / "make.py")
note = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(note)
credits, move, units, DAY, HOUR = note.credits, note.move, note.units, note.DAY, note.HOUR

ITEMS, PLACES, TILLS = ("ore", "plate", "fuel", "lamp"), ("foundry", "aurora", "borealis", "quarry"), ("treasury", "treasury", "aurora-till", "wallet:pilot-1")
SHIPS = {"ship:hauler-1": "hauler", "ship:hauler-2": "hauler", "smelter-1": "smelter", "ship:scout-1": "scout"}
PILOTS, PARTIES = ("pilot-1", "pilot-2", "pilot-3", None), ("vega", "kestrel", "pilot-1", "pilot-2", "lantern-works", "stranger", None)
PURPOSES, METRICS = ("sell-plates", "bring-ore", "smelt", "forgotten", None), ("plates-sold", "sites")
KINDS = {"pilot-1": "member", "pilot-2": "member", "pilot-3": "member", "lantern": "self", "vega": "independent", "kestrel": "autonomous", "lantern-works": "related"}
MONEY = ("asset:cash asset:restricted asset:receivable asset:advance asset:lent asset:stock asset:wip:fuel asset:plant asset:plant:building asset:right liability:payable "
         "liability:deposit liability:unearned liability:tax liability:borrowed liability:interest liability:declared liability:provision equity:opening equity:contributed "
         "equity:distributed revenue:goods revenue:service:repair revenue:interest revenue:support revenue:grant revenue:recovery revenue:gain expense:goods expense:fuel "
         "expense:supplies expense:upkeep expense:labor expense:fee expense:freight expense:premium expense:waste expense:loss:pirates expense:shrinkage expense:impairment "
         "expense:credit expense:interest expense:tax expense:penalty expense:aid expense:other").split()
GOODS = ("held:free held:reserved held:transit held:service held:away in:opening in:bought in:mined in:made in:salvaged in:looted in:given out:sold out:used out:spent "
         "out:lost out:given").split()


class World:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.rows, self.gaps, self.lots = [], [], 0
        self.first = self.r.choice((0, 3, 10))
        self.last = self.first + self.r.choice((4, 7, 14))
        self.known = self.last + self.r.choice((0, 0, 1, 5))
        self.start()
        for _ in range(self.r.randrange(3, 45)):
            getattr(self, self.r.choice(ACTS))()

    def pick(self, *choices):
        return self.r.choice(choices)

    def names(self, *wanted):
        pools = {"place": PLACES, "item": ITEMS, "purpose": PURPOSES, "actor": PILOTS, "party": PARTIES}
        return {name: chosen for name in wanted if (chosen := self.r.choice(pools[name]))}

    def lot(self, kind):
        self.lots += 1
        return f"{kind}-{self.lots}"

    def say(self, kind, *moves, day=None, late=None, **at):
        day = self.r.randrange(2 * self.last + 6) / 2 if day is None else day
        late = self.pick(0, 0, 0, 0, 1, 6) if late is None else late
        row = note.entry(f"e{len(self.rows):03}", kind, day, *moves, known=day + late, **{**self.names("actor", "purpose"), **at})
        if self.r.random() < 0.03 and not any(m["clears"] for m in moves):
            row[self.pick("effectiveMs", "admittedMs")] = None
        self.rows.append(row)
        return day, late

    def till(self):
        return f"asset:cash place={self.r.choice(TILLS)}"

    def start(self):
        r = self.r
        moves = [credits(r.randrange(1, 90_000), "equity:opening", self.till()) for _ in range(3)]
        for item in ITEMS:
            moves += note.goods(item, r.randrange(1, 90), r.randrange(1, 40_000), r.choice(PLACES), basis=self.pick("observed", "estimated"))
        for ship, kind in SHIPS.items():
            moves += note.asset(kind, ship, r.randrange(1, 90_000), r.choice(PLACES))
        self.say("open", *moves, day=0, late=0)

    def buy(self):
        amount, by = self.r.randrange(1, 9_000), self.pick(self.till(), f"liability:payable lot={self.lot('bill')}")
        self.say("buy", *note.bought(self.r.choice(ITEMS), self.r.randrange(1, 60), amount, by), **self.names("place", "party"))

    def sell(self):
        lot = self.lot("bill")
        by, extra = self.pick((self.till(), ()), (f"asset:receivable lot={lot}", (move(self.r.randrange(1, 30) * DAY, "clock", f"memo:contra lot={lot}", f"memo:due lot={lot}"),)))
        self.say("sell", *note.sold(self.r.randrange(1, 40), self.r.randrange(1, 900), self.r.randrange(1, 300), by, self.r.choice(ITEMS)), *extra, **self.names("place", "party"))

    def settle(self):
        bills = [m["to"] | {"party": row["at"].get("party")} for row in self.rows for m in row["moves"] if m["to"]["account"] in ("asset:receivable", "asset:lent")]
        if bills:
            bill = self.r.choice(bills)
            self.say("pay", {**credits(self.r.randrange(1, 9_000), "asset:receivable", self.till()), "from": bill}, **self.names("party"))

    def trip(self):
        lot, ship, place = self.lot("trip"), self.pick(*SHIPS), self.r.choice(PLACES)
        fuel, cost, day = self.r.randrange(1, 9), self.r.randrange(1, 4_000), self.r.randrange(2 * self.last) / 2
        pilot, wip = self.r.choice(PILOTS), f"asset:wip:fuel place={place} lot={lot}"
        self.say("begin", note.opens("run", lot), move(1, "count", f"memo:contra lot={ship}", f"memo:open:busy lot={ship}"),
                 credits(cost, f"asset:stock place={place} item=fuel", wip), units("fuel", fuel, "held:free", "out:used"), day=day, late=0, place=place, actor=pilot)
        self.rows += [note.works(f"{lot}-hours", day + 1, pilot or "pilot-9", ship, work=self.r.randrange(1, 20), travel=2, idle=1)]
        if self.r.random() < 0.6:
            self.say("yield", credits(cost, wip, f"asset:stock place={place} item=ore"), units("ore", self.r.randrange(1, 40), "in:mined", "held:free"),
                     move(1, "count", f"memo:open:run lot={lot}", f"memo:contra lot={lot}"), move(1, "count", f"memo:open:busy lot={ship}", f"memo:contra lot={ship}"),
                     day=day + 2, late=0, place=place, actor=pilot)

    def begin(self):
        kind, lot, item, place = self.pick("job", "parcel", "unresolved", "build", "contract"), self.lot("job"), self.r.choice(ITEMS), self.r.choice(PLACES)
        amount, cost = self.r.randrange(1, 30), self.r.randrange(1, 5_000)
        hold = {"parcel": "held:away", "contract": "held:transit"}.get(kind, "held:reserved")
        self.say("begin", note.opens(kind, lot), credits(cost, f"asset:stock item={item} lot=-", f"asset:stock item={item}"), units(item, amount, "held:free lot=-", hold),
                 credits(self.r.randrange(1, 900), self.till(), self.pick("asset:wip:fee", "asset:restricted", "asset:plant:building item=hall")),
                 units("plate", self.r.randrange(1, 9), "memo:contra", "memo:open:product:plate"), credits(self.r.randrange(1, 900), "memo:contra", "memo:committed"),
                 place=place, lot=lot, **self.names("party"))

    def custody(self):
        lot, amount = self.lot("crates"), self.r.randrange(2, 40)
        day, _ = self.say("begin", note.opens("custody", lot), units("lamp", amount, "custody:owner", "held:custody"), lot=lot, late=0, **self.names("place", "party"))
        self.say("yield", units("lamp", self.r.randrange(1, amount), "held:custody", "custody:owner"), day=day + 1, late=0, lot=lot, **self.names("place", "party"))

    def owe(self):
        lot, amount = self.lot("loan"), self.r.randrange(1, 9_000)
        account = self.pick("liability:borrowed", "liability:deposit", "liability:unearned", "asset:lent", "asset:advance")
        pair = (self.till(), account) if account.startswith("asset") else (account, self.till())
        day, late = self.say("pay", credits(amount, *pair), note.due(lot, self.pick(*PARTIES[:4]), self.r.randrange(1, 40)), lot=lot, **self.names("party"))
        if self.r.random() < 0.5:
            self.say("pay", credits(self.r.randrange(1, 2 * amount), *reversed(pair)), day=day + 2, late=late, lot=lot, **self.names("party"))

    def promise(self):
        lot, account = self.lot("promise"), self.pick("memo:committed", "memo:promised", "memo:claimed", "memo:exposed", "memo:claimed:pledge", "memo:exposed:pledge")
        unit = self.pick("cr", "cr", "item:plate")
        self.say("begin", note.opens("claim", lot), move(self.r.randrange(1, 9_000), unit, *self.pick(("memo:contra", account), ("memo:contra", account), (account, "memo:contra"))),
                 note.due(lot, "vega", self.r.randrange(1, 40)), lot=lot, party=self.pick("vega", "kestrel"))

    def count(self):
        r, day = self.r, self.r.randrange(2 * self.last) / 2
        moves, item, place, till = [], r.choice((*ITEMS, "relic")), r.choice(PLACES), r.choice(TILLS)
        name = f"e{len(self.rows):03}"
        if r.random() < 0.7:
            amount, found = r.randrange(1, 700), r.random() < 0.5
            ends = ("equity:unidentified:found", f"asset:cash place={till}") if found else (f"asset:cash place={till}", "equity:unidentified:missing")
            moves += [credits(amount, *(end if "asset" in end else f"{end} place={till}" for end in ends)), *note.seen(r.randrange(0, 9_000), till)]
            self.gaps.append([f"{name}:0", moves[0], amount, day])
        if r.random() < 0.7:
            amount, found, cost = r.randrange(1, 9), r.random() < 0.5, r.randrange(1, 900)
            at = f"place={place} item={item}"
            self.gaps.append([f"{name}:{len(moves)}", units(item, amount, *(("in:found", "held:free") if found else ("held:free", "out:missing"))), amount, day])
            moves += [units(item, amount, f"in:found place={place}", f"held:free place={place}") if found else units(item, amount, f"held:free place={place}", f"out:missing place={place}")]
            self.gaps[-1][1] = moves[-1]
            ends = (f"equity:unidentified:found {at}", f"asset:stock {at}") if found else (f"asset:stock {at}", f"equity:unidentified:missing {at}")
            moves += [credits(cost, *ends)] if item != "relic" and r.random() < 0.6 else []
            moves += note.seen(r.randrange(0, 90), place, item)
        self.say("count", *(moves or note.seen(r.randrange(0, 90), place, item)), day=day, late=0, **self.pick({}, {}, {"actor": "pilot-3"}))

    def explain(self):
        if not self.gaps:
            return
        gap = self.r.choice(self.gaps)
        name, root, left, day = gap
        amount = self.r.randrange(1, left + 1)
        gap[2] -= amount
        if not gap[2]:
            self.gaps.remove(gap)
        inward, money = "found" in root["from"]["account"], root["unit"] == "cr"
        other = {"account": self.pick("revenue:service", "asset:receivable", "asset:cash") if money and inward else self.pick("expense:fee", "asset:cash", "asset:restricted") if money
                 else self.pick("in:looted", "held:free") if inward else self.pick("out:lost", "held:free", "held:away"), "place": self.pick("treasury", "foundry")}
        ends = {"from": other, "to": root["from"]} if inward else {"from": root["to"], "to": other}
        self.say("apply", {**root, **ends, "amount": str(amount), "clears": name}, day=day + self.pick(0, 0, 1, 5), late=self.pick(0, 4), **self.names("party"))

    def member(self):
        party, amount = self.pick("pilot-1", "pilot-2", "vega"), self.r.randrange(1, 9_000)
        ends = self.pick(("equity:contributed", self.till()), (self.till(), "equity:distributed"), (self.till(), "expense:labor"), (f"liability:payable lot={self.lot('pay')}", "expense:labor"))
        self.say("pay", credits(amount, *ends), party=party)

    def fund(self):
        fund = f"asset:restricted place=treasury lot={self.pick('hall-fund', 'war-fund')}"
        ends = self.pick(("equity:contributed", fund), (fund, "expense:supplies"), (self.till(), fund), (fund, self.till()))
        self.say("post", credits(self.r.randrange(1, 9_000), *ends))

    def share(self):
        lot = self.pick("series-1", "series-1", "series-1", "series-2")
        owner = lambda: f"holder:register lot={lot} party={self.r.choice(PARTIES) or '-'}"
        ends = self.pick((f"holder:outstanding lot={lot}", owner()), (f"holder:outstanding lot={lot}", owner()), (owner(), owner()), (owner(), f"holder:outstanding lot={lot}"))
        if ends[0] != ends[1]:
            self.say("post", move(self.r.randrange(1, 900), self.pick("share:lantern-a", "share:lantern-a", "share:lantern-a", "debt:lantern-b"), *ends))

    def reach(self):
        self.say("measure", move(self.r.randrange(1, 90), f"metric:{self.r.choice(METRICS)}", "outcome:measured", "outcome:achieved"))

    def think(self):
        self.say("work", move(self.r.randrange(1, 9_000), self.pick("tokens", "micro_usd"), "operator:budget", "operator:spent"))

    def fly(self):
        ship = self.pick(*SHIPS, None, "ship:unknown")
        acts = {act: self.r.randrange(1, 30) for act in ("work", "travel", "wait", "idle", "offline") if self.r.random() < 0.4} or {"work": 1}
        lot = lambda act: f" lot={ship}" if ship and act != "offline" else ""
        self.say("work", *(move(hours * HOUR, "ms", "time:available", f"time:{act}{lot(act)}") for act, hours in acts.items()))

    def transfer(self):
        r, (here, there) = self.r, self.r.sample(PLACES, 2)
        ship, item, cost = self.pick(*SHIPS), r.choice(ITEMS), r.randrange(1, 9_000)
        kind = SHIPS[ship]
        choices = ([credits(cost, f"asset:plant place={here} lot={ship} item={kind}", f"asset:plant place={there} lot={ship} item={kind}"),
                    units(kind, 1, f"held:service place={here} lot={ship}", f"held:service place={there} lot={ship}")],
                   [credits(cost, f"asset:stock place={here} item={item}", f"asset:stock place={there} item={item}"), units(item, 3, f"held:free place={here}", f"held:free place={there}")],
                   [credits(cost, f"asset:stock place={here} item=lamp", f"asset:plant place={here} lot={ship} item=lamp"), units("lamp", 1, f"held:free place={here}", f"held:service place={here} lot={ship}")],
                   [credits(cost, f"asset:plant place={here} lot={ship} item={kind}", self.till()), units(kind, 1, f"held:service place={here} lot={ship}", "out:sold")])
        self.say("move", *r.choice(choices))

    def look(self):
        ship = self.pick(*SHIPS)
        self.say("count", *note.seen(self.r.randrange(3), self.r.choice(PLACES), SHIPS[ship], lot=ship))

    def loot(self):
        self.say("gain", units("relic", self.r.randrange(1, 40), "in:looted", f"held:free place={self.r.choice(PLACES)}"))

    def blank(self):
        item, amount, place = self.r.choice((*ITEMS, "relic")), self.r.randrange(1, 9), self.r.choice(PLACES)
        ends = self.pick(("in:looted", f"held:free place={place}"), (f"held:free place={place}", "out:sold"))
        self.say("gain", units(item, amount, *ends), move(amount, f"unpriced:{item}", *ends))

    def wild(self):
        r, moves = self.r, []
        for _ in range(r.randrange(1, 4)):
            accounts, unit = self.pick((MONEY, "cr"), (MONEY, "cr"), (MONEY, "cr"), (GOODS, f"item:{r.choice(ITEMS)}"))
            a, b = r.sample(accounts, 2)
            lot = lambda: f" lot={self.pick('job-1', 'bill-2', 'trip-3')}" if r.random() < 0.3 else ""
            moves.append(move(r.randrange(1, 5_000), unit, a + lot(), b + lot(), basis=self.pick("observed", "agreed", "allocated", "estimated", "asserted")))
        self.say("post", *moves, **self.names("place", "item", "party"))

    def policy(self):
        r, start, end, told = self.r, self.first, self.last, self.pick(1, 1, 12)
        prior = self.pick(None, (max(0, start - 7), start, start), (max(0, start - 7), start, start), (start, end, end) if self.known > end else None, (0, max(0, start - 2), start) if start else None)
        prior = prior if prior and prior[0] < prior[1] else None
        rule = lambda number, status: {"revision": number, "effectiveMs": str(number * DAY), "admittedMs": str((number + told) * DAY), "status": status, "officer": "pilot-2",
                                       "authority": "vote-1", "ceiling": r.choice((None, "5000"))}
        level = lambda: self.pick("initiative", "project", "order", "standing")
        make = lambda key, parent, *goals: {"id": key, "parent": parent, "title": key.title(), "level": level(), "aim": "earn", "goals": [{"metric": metric, "amount": str(r.randrange(0, 60))} for metric in goals],
                                            "revisions": self.pick([], [rule(1, "active")], [rule(1, "active"), rule(2, "paused")])}
        purposes = self.pick([], [make("plates", None), make("sell-plates", "plates", "plates-sold"), make("smelt", "plates", "sites", "plates-sold"), make("bring-ore", self.pick(None, "smelt"))])
        limits = self.pick({}, {}, {"idleMs": str(r.randrange(1, 12) * DAY), "freshMs": str(r.randrange(1, 4) * DAY), "unexplained": str(r.choice((10, 100, 900))), "reason": "we count seldom"})
        places = [{"id": "aurora", "parent": self.pick(None, "far-away"), "kind": "station"}, {"id": "aurora-till", "parent": "aurora", "kind": "account"}, {"id": "treasury", "parent": None, "kind": "account"},
                  {"id": "wallet:pilot-1", "parent": None, "kind": "account"}, {"id": "foundry", "parent": None, "kind": "refinery"}]
        return {**note.policy(end, known=self.known, first=start, prior=prior, parties=KINDS), "materiality": "1000", "places": places, "purposes": purposes, "limits": limits}


ACTS = ("buy sell settle trip begin custody owe promise count count explain explain member fund share reach think fly transfer look loot blank wild").split()


def pair(seed):
    world = World(seed)
    return world.rows, world.policy()


if __name__ == "__main__":
    for part in pair(int(sys.argv[1])):
        print("\n".join(map(json.dumps, part)) if isinstance(part, list) else json.dumps(part))
