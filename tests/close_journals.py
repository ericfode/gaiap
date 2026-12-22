"""Random journals and policies of the Lantern world: python3 tests/close_journals.py SEED prints one pair"""

import collections
import json
import random
import sys

from close_reference import cell_of, is_product, of, real, share

HALF = 43_200_000
DAY = 2 * HALF
ITEMS = ("water", "ice", "plate")
PLACES = ("aurora", "borealis", "treasury", "hold:kestrel", None)
LOTS = ("job:1", "order-2", "ship:lamp-1", "ship-2", "shipyard-1", None, None, None, None)
WORKS = ("job:1", "job:2", "job:3", None)
PURPOSES = ("guest-water", "borealis-run", "plates", None)
ACTORS = ("pilot-1", "pilot-2", None)
PARTIES = ("guests", "vega", "kestrel", "lantern-works", "pilot-1", None)
METRICS = ("guests", "plates")
SERVICES = ("revenue:service", "revenue:service:mission", "revenue:service:mission", "revenue:service:fare", "revenue:service:guests", "revenue:service:repair")
FATES = ("raid", "pirates", "seizure", "boarding", "decay", "accident", "storm", "storm", None, None)
STATED = (("exchange_credits_earned", "by-faction-orders", -1), ("exchange_credits_earned", "between-members", 1), ("exchange_credits_earned", "own-account", 1),
          ("exchange_credits_earned", "away-from-exchanges", -1), ("ore_mined", "own-account", 1), ("items_crafted", "by-facilities", -1), ("items_crafted", "own-account", 1),
          ("other_income", "kind-of-service", -1), ("other_income", "own-account", 1), ("other_income", "wrecks-sold", 1), ("ships_lost", "own-account", 1), ("ships_lost", "cause-of-loss", -1),
          ("ships_lost", "kind-of-asset", 1), ("time_played", "hours-not-recorded", 1), ("posted_purchases", "tax-and-fee", -1), ("trades_completed", "several-fills", -1))
BASES = ("observed", "observed", "observed", "agreed", "allocated", "estimated", "asserted", "unexplained")
MONEY = ("asset:cash", "asset:cash", "asset:restricted", "asset:receivable", "asset:allowance", "asset:advance", "asset:lent", "asset:stock", "asset:stock", "asset:writedown",
         "asset:wip", "asset:plant", "asset:plant:building", "asset:wear", "asset:right", "liability:payable", "liability:deposit", "liability:unearned", "liability:tax",
         "liability:borrowed", "liability:interest", "liability:declared", "liability:provision", "equity:opening", "equity:contributed", "equity:distributed",
         "equity:unidentified", "revenue:goods", "revenue:service", "revenue:service:mission", "revenue:service:guests", "revenue:interest", "revenue:support", "revenue:grant", "revenue:recovery", "revenue:gain",
         "expense:goods", "expense:fuel", "expense:supplies", "expense:upkeep", "expense:labor", "expense:fee", "expense:freight", "expense:premium", "expense:wear",
         "expense:idle", "expense:waste", "expense:loss", "expense:loss:raid", "expense:loss:seizure", "expense:shrinkage", "expense:impairment", "expense:credit", "expense:interest", "expense:tax",
         "expense:penalty", "expense:aid", "expense:other")
GOODS = ("held:free", "held:free", "held:free", "held:reserved", "held:transit", "held:job", "held:service", "held:away", "in:opening", "in:bought", "in:mined", "in:made",
         "in:salvaged", "in:looted", "in:given", "in:found", "out:sold", "out:used", "out:spent", "out:lost", "out:given", "out:missing")
FAMILIES = {
    "money": (MONEY, ("cr",)), "goods": (GOODS, tuple(f"item:{i}" for i in ITEMS)), "blank": (GOODS, tuple(f"unpriced:{i}" for i in ITEMS[:2])),
    "custody": (("held:custody", "custody:owner"), tuple(f"item:{i}" for i in ITEMS)),
    "time": (("time:available", "time:work", "time:travel", "time:wait", "time:idle", "time:offline"), ("ms",)),
    "operator": (("operator:budget", "operator:spent", "operator:imputed"), ("tokens", "micro_usd")),
    "outcome": (("outcome:measured", "outcome:achieved", "outcome:claimed"), tuple(f"metric:{m}" for m in METRICS)),
    "shares": (("holder:outstanding", "holder:register", "memo:contra"), ("share:lantern-a",)),
    "promise": (("memo:contra", "memo:committed", "memo:promised", "memo:claimed", "memo:exposed"), ("cr", "item:plate")),
    "work": (("memo:contra", "memo:open:job", "memo:open:claim", "memo:open:ask"), ("count",)),
    "product": (("memo:contra", "memo:open:product", "memo:open:product", "memo:open:busy"), tuple(f"item:{i}" for i in ITEMS)), "due": (("memo:contra", "memo:due"), ("clock",))}
WEIGHTS = {"money": 12, "goods": 8, "blank": 2, "custody": 1, "time": 2, "operator": 1, "outcome": 3, "shares": 1, "promise": 2, "work": 1, "product": 1, "due": 1}


class Maker:
    sloppy = 0.06

    def __init__(self, seed):
        self.r = random.Random(seed)
        self.rows, self.open, self.level = [], [], {}
        self.span = self.r.choice((2, 4, 6)) * HALF
        self.start = self.r.choice((0, 1, 3, 4)) * self.span
        self.end = self.start + self.span
        self.known = self.end + self.r.choice((0, 0, 2, 6)) * HALF
        self.last = self.end + 4 * HALF

    def dims(self, chance=0.75):
        r = self.r
        table = {"place": PLACES, "item": (*ITEMS, None), "lot": LOTS, "purpose": PURPOSES, "actor": ACTORS, "party": PARTIES}
        return {k: v for k in table if (v := r.choice(table[k])) and r.random() < chance}

    def end_of(self, account):
        r, out = self.r, {"account": account}
        for key, value in self.dims(0.3).items():
            out[key] = value
        if r.random() < 0.05:
            out[r.choice(("place", "item", "lot", "purpose", "actor", "party"))] = None
        return out

    def amount(self):
        return self.r.choice((1, 2, 3, 5, 8, 10, 13, 20, 40, 100))

    def move(self, family, basis=None):
        r = self.r
        accounts, units = FAMILIES[family]
        unit = r.choice(units)
        size = self.amount()
        if family == "time":
            size *= 3_600_000
        if family == "due":
            size = r.randrange(0, self.last // HALF + 1) * HALF + 1
        return {"unit": unit, "amount": str(size), "from": self.end_of(r.choice(accounts)), "to": self.end_of(r.choice(accounts)), "basis": basis or r.choice(BASES), "clears": None}

    def add(self, kind, moves, at=None, time=None, evidence=None, corrects=None, revision=1, admitted=None):
        r = self.r
        time = r.randrange(0, self.last // HALF + 1) * HALF if time is None else time
        late = r.choice((0, 0, 0, 0, 1, 3, 8)) * HALF
        seen = time + r.choice((0, 0, late))
        told = max(seen, time + late) if admitted is None else admitted
        clocks = [time, min(seen, told), told]
        if corrects is None and r.random() < self.sloppy:
            clocks[r.randrange(3)] = None
        at = self.dims() if at is None else at
        moves = [m for m in moves if cell_of(at, m["unit"], m["from"]) != cell_of(at, m["unit"], m["to"])] or [self.fallback()]
        key = f"e{len(self.rows):03}"
        proof = ([] if r.random() < 0.12 else [f"proof-{key}"]) if evidence is None else evidence
        self.rows.append({"format": "gaiap-ledger/2", "entity": "lantern", "source": "books", "epoch": "s1", "id": key, "kind": kind,
                          "effectiveMs": clocks[0] if clocks[0] is None else str(clocks[0]), "observedMs": clocks[1] if clocks[1] is None else str(clocks[1]),
                          "admittedMs": clocks[2] if clocks[2] is None else str(clocks[2]), "revision": revision, "corrects": corrects, "evidence": proof,
                          "at": at, "moves": moves})
        return self.rows[-1]

    def anything(self):
        r = self.r
        names = list(WEIGHTS)
        moves = [self.move(r.choices(names, [WEIGHTS[n] for n in names])[0]) for _ in range(r.choice((1, 1, 2, 3, 5)))]
        row = self.add(r.choice(("post", "sell", "judge", "method")), moves)
        self.note_open(row)

    def note_open(self, row):
        for i, m in enumerate(row["moves"]):
            ends = [m[k]["account"] == "equity:unidentified" for k in ("from", "to")]
            if ends[0] != ends[1] and m["clears"] is None:
                self.open.append([row, i, ends[0], int(m["amount"])])

    def trade(self):
        r, item, place = self.r, self.r.choice(ITEMS), self.r.choice(PLACES[:2])
        units, price, cost = r.randrange(1, 12), r.randrange(1, 30), r.randrange(1, 20)
        purse = {"account": "asset:cash", "place": "treasury"}
        mv = lambda amount, unit, a, b, basis="observed": {"unit": unit, "amount": str(amount), "from": a, "to": b, "basis": basis, "clears": None}
        end = lambda account, **more: {"account": account, "item": item, "place": place, **more}
        if r.random() < 0.5:
            moves = [mv(units * price, "cr", purse, end("asset:stock")), mv(units, f"item:{item}", end("in:bought"), end("held:free"))]
            if r.random() < 0.2:
                moves[1:] = [moves[1], mv(units, f"unpriced:{ITEMS[0]}", {**end("in:bought"), "item": None}, end("held:free"))]
        else:
            moves = [mv(units * price, "cr", end("revenue:goods"), purse), mv(units, f"item:{item}", end("held:free"), end("out:sold"))]
            if r.random() < 0.8:
                moves.append(mv(units * cost, "cr", end("asset:stock"), end("expense:goods"), "allocated"))
            if r.random() < 0.3:
                moves.append(mv(r.randrange(1, units + 1), f"unpriced:{item}", end("held:free"), end("out:sold")))
        self.add("trade", moves, at={k: v for k, v in self.dims().items() if k in ("purpose", "actor", "party")})

    def craft(self):
        r, moves = self.r, []
        lot, place = r.choice(WORKS), r.choice(PLACES[:2])
        mv = lambda amount, unit, a, b: moves.append({"unit": unit, "amount": str(amount), "from": a, "to": b, "basis": "observed", "clears": None})
        shelf, gone, made = ({"account": account, "place": place, "lot": lot if account != "held:free" else None}
                             for account in ("held:free", r.choice(("out:spent", "out:spent", "out:used")), r.choice(("in:made", "in:made", "in:mined"))))
        if lot and r.random() < 0.5:
            mv(1, "count", *r.sample(({"account": "memo:contra", "lot": lot}, {"account": "memo:open:job", "lot": lot}), 2))
        for item in r.sample(ITEMS, r.choice((0, 1, 2, 2))):
            units = r.randrange(1, 12)
            mv(units, f"item:{item}", shelf, gone)
            if r.random() < 0.7:
                mv(r.randrange(1, units + 1), f"unpriced:{item}", shelf, gone)
        for item in r.sample(ITEMS, r.choice((0, 1, 1, 2))):
            units = r.randrange(1, 9)
            mv(units, f"item:{item}", made, shelf)
            if r.random() < 0.8:
                mv(r.randrange(1, units + 1), f"unpriced:{item}", made, shelf)
            if r.random() < 0.7:
                mv(r.randrange(1, 40), "cr", {"account": "asset:wip", "lot": lot}, {"account": "asset:stock", "item": item, "place": place, "lot": None})
        if r.random() < 0.3:
            r.shuffle(moves)
        if moves:
            self.add("craft", moves, at={k: v for k, v in self.dims().items() if k in ("purpose", "actor")})

    def count(self):
        r = self.r
        item, place = r.choice((*ITEMS, None)), r.choice(PLACES[:3])
        unit = f"item:{item}" if item else "cr"
        at = {k: v for k, v in (("place", place), ("item", item), ("lot", r.choice(LOTS) if r.random() < 0.2 else None)) if v}
        mv = lambda amount, unit, a, b, basis="observed": {"unit": unit, "amount": str(amount), "from": {"account": a}, "to": {"account": b}, "basis": basis, "clears": None}
        if r.random() < 0.15:
            self.add("count", [mv(1, "count", "memo:contra", "memo:unknown")], at=at)
            return
        key, size = (unit, tuple(at.items())), r.randrange(0, 60)
        before = self.level.get(key, 0)
        self.level[key] = size
        moves = [mv(1, "count", "memo:contra", "memo:counted")]
        if size != before:
            moves.append(mv(abs(size - before), unit, *(("memo:contra", "memo:counted") if size > before else ("memo:counted", "memo:contra"))))
        if r.random() < 0.6:
            gap = r.randrange(1, 9)
            books = "held:free" if item else "asset:cash"
            strange = ("in:found", "out:missing") if item else ("equity:unidentified", "equity:unidentified")
            moves.append(mv(gap, unit, strange[0], books, "unexplained") if r.random() < 0.5 else mv(gap, unit, books, strange[1], "unexplained"))
        self.note_open(self.add("count", moves, at=at))

    def clear(self):
        r = self.r
        if not self.open:
            return
        root = r.choice(self.open)
        row, index, inward, rest = root
        if row["effectiveMs"] is None or row["admittedMs"] is None or rest == 0:
            return
        amount = r.randrange(1, rest + 1)
        root[3] -= amount
        move = self.move("money")
        move.update(amount=str(amount), clears=f"{row['id']}:{index}")
        own = dict(row["moves"][index]["from" if inward else "to"])
        for key in ("place", "item", "lot"):
            own.setdefault(key, row["at"].get(key))
        side, other = ("to", "from") if inward else ("from", "to")
        move[side] = own
        while move[other]["account"] == "equity:unidentified":
            move[other] = self.end_of(r.choice(MONEY))
        time = min(int(row["effectiveMs"]) + r.choice((0, 0, 1, 2, 4)) * HALF, self.last)
        told = max(time, int(row["admittedMs"])) + r.choice((0, 0, 1, 4)) * HALF
        made = self.add("classify", [move], time=time, admitted=told)
        if made["effectiveMs"] is None or made["admittedMs"] is None:
            made["effectiveMs"], made["observedMs"], made["admittedMs"] = str(time), str(time), str(told)

    def correct(self):
        r = self.r
        done = {row["corrects"] for row in self.rows}
        free = [row for row in self.rows if row["id"] not in done and None not in (row["effectiveMs"], row["admittedMs"])]
        if not free:
            return
        prior = r.choice(free)
        moves = [{**m, "from": m["to"], "to": m["from"], "clears": None} for m in prior["moves"]]
        if r.random() < 0.6:
            moves.append(self.move("money"))
        told = int(prior["admittedMs"]) + r.choice((0, 1, 2, 5)) * HALF
        row = self.add(r.choice((prior["kind"], "method")), moves, at=prior["at"], time=int(prior["effectiveMs"]), corrects=prior["id"], revision=prior["revision"] + 1, admitted=told, evidence=self.proof_again(prior))
        self.note_open(row)

    def proof_again(self, prior):
        return self.r.choice((None, None, [], prior["evidence"], [*prior["evidence"], f"proof-{len(self.rows)}"])) if self.sloppy else None

    def reopens(self):
        r = self.r
        if not self.sloppy:
            return
        time = r.choice((0, 0, 0, 1, 3, 6)) * HALF
        seen = time + r.choice((0, 1, 2, 3, 9)) * HALF
        opened = move(self.amount(), "cr", end("equity:opening"), end(r.choice(("asset:cash", "asset:cash", "asset:restricted")), place=r.choice(PLACES)), r.choice(("observed", "observed", "asserted")))
        row = self.add("open", [opened], at={}, time=time, admitted=seen + r.choice((0, 1)) * HALF)
        row.update(effectiveMs=str(time), observedMs=str(seen), admittedMs=row["admittedMs"] or str(seen))
        for asked in ("amount", "from") if r.random() < 0.2 else ():
            self.looks_at(opened["to"].get("place"), int(opened["amount"]) - (asked == "amount"), r.choice((time, seen)), seen)

    def looks_at(self, place, size, time, told):
        contra, counted = end("memo:contra"), end("memo:counted")
        self.add("count", [m for m in (move(1, "count", contra, counted), move(size, "cr", contra, counted)) if m["amount"] != "0"], at={"place": place} if place else {}, time=time, admitted=max(told, time))

    def fallback(self):
        return {"unit": "cr", "amount": "1", "from": {"account": "equity:contributed"}, "to": {"account": "asset:cash"}, "basis": "observed", "clears": None}

    def twin(self):
        if self.rows:
            row = self.r.choice(self.rows)
            if row["corrects"] is None and row["evidence"] and all(m["clears"] is None for m in row["moves"]):
                again, way = {**row, "id": f"e{len(self.rows):03}"}, self.r.choice(("same", "same", "later", "purpose", "actor"))
                if way == "later":
                    again.update({key: str(int(row[key]) + HALF) for key in ("effectiveMs", "observedMs", "admittedMs") if row[key] is not None})
                if way in ("purpose", "actor"):
                    again["at"] = {**row["at"], way: self.r.choice(PURPOSES if way == "purpose" else ACTORS)}
                self.rows.append(again)
                self.note_open(again)

    def journal(self):
        r = self.r
        opening = [self.move("money", "observed") for _ in range(3)] + [self.move("goods", "observed") for _ in range(2)]
        for m in opening:
            m["from"] = {**m["from"], "account": "equity:opening" if m["unit"] == "cr" else "in:opening"}
            m["to"] = {**m["to"], "account": r.choice(("asset:cash", "asset:stock")) if m["unit"] == "cr" else "held:free"}
        self.add("open", opening, time=0, admitted=0)
        self.rows[0].update(effectiveMs="0", observedMs="0", admittedMs="0")
        steps = (self.anything, self.anything, self.trade, self.trade, self.craft, self.craft, self.count, self.clear, self.correct, self.twin, self.reopens)
        for _ in range(r.choice((3, 8, 15, 30))):
            r.choice(steps)()
        lines = [json.dumps(row, separators=(",", ":")) for row in self.rows]
        if r.random() < 0.3:
            lines.append(r.choice(lines))
        return "\n".join(lines) + "\n"

    def revisions(self):
        r, out, effective, admitted = self.r, [], 0, 0
        for n in range(r.choice((0, 1, 1, 2))):
            effective += r.randrange(n, 6) * HALF + n
            admitted = max(admitted, effective) + r.randrange(0, 3) * HALF
            out.append({"revision": n + 1, "effectiveMs": str(effective), "admittedMs": str(admitted), "status": r.choice(("active", "paused", "closed")),
                        "officer": r.choice(("steward", "marshal")), "authority": f"vote-{n}", "ceiling": r.choice((None, "500"))})
        return out

    def bridge(self, subjects):
        r, most = self.r, self.r.choice(subjects[:3])
        rows = [{"subject": r.choice((most, most, most, r.choice(subjects)))["id"], "metric": metric, "why": why, "amount": str(sign * r.choice((0, 1, 4, 30)))} for metric, why, sign in STATED if r.random() < 0.8]
        return {"bridge": rows, **({"ships": r.choice((["plate"], []))} if r.random() < 0.5 else {})}

    def policy(self):
        r = self.r
        period = {"fromMs": str(self.start), "toMs": str(self.end), "knownByMs": str(self.known)}
        prior = None
        shape = r.choice((None, "next", "next", "same", "gap"))
        if shape == "next" and self.start >= self.span:
            prior = {"fromMs": str(self.start - self.span), "toMs": str(self.start), "knownByMs": str(min(self.start + r.choice((0, 1, 4)) * HALF, self.known))}
        if shape == "same" and self.known > self.end:
            prior = {**period, "knownByMs": str(self.end)}
        if shape == "gap" and self.start > self.span:
            prior = {"fromMs": "0", "toMs": str(self.span), "knownByMs": str(self.span)}
        goals = lambda: [{"metric": m, "amount": str(r.choice((0, 1, 5, 20)))} for m in METRICS if r.random() < 0.5]
        tree = [("guest-water", None), ("borealis-run", "guest-water"), ("plates", None), ("unused", "plates")]
        purposes = [{"id": name, "parent": up, "title": name, "level": r.choice(("initiative", "project", "order", "standing")),
                     "aim": r.choice(("earn", "make", "serve")), "goals": goals(), "revisions": self.revisions()} for name, up in tree]
        if r.random() < 0.3:
            purposes = purposes[2:]
        places = [{"id": "aurora", "parent": "system-1", "kind": "station"}, {"id": "borealis", "parent": "aurora", "kind": "station"},
                  {"id": "system-1", "parent": None, "kind": "system"}, {"id": "treasury", "parent": None, "kind": "account"},
                  *r.choice(([], [{"id": "hold:kestrel", "parent": "pilot-1", "kind": "ship"}, {"id": "pilot-1", "parent": None, "kind": "pilot"}]))]
        places = [p for p in places if r.random() < 0.8]
        kinds = ("self", "member", "related", "independent", "autonomous", "authority", "unknown")
        parties = [{"id": p, "kind": r.choice(kinds)} for p in PARTIES if p and r.random() < 0.7]
        uses = [{"item": i, "place": place, "designation": r.choice(("supply", "sale"))} for i in ITEMS for place in r.sample((None, "aurora", "borealis", "treasury"), 2) if r.random() < 0.6]
        quotes = [{"item": r.choice(ITEMS), "place": r.choice(("aurora", "borealis")), "side": r.choice(("bid", "ask")), "price": str(r.randrange(0, 30)),
                   "depth": r.choice((None, "0", "5", "50")), "atMs": str(max(self.end - r.randrange(-2, r.choice((3, 7, 40))) * HALF // 2, 0))} for _ in range(r.randrange(0, 25))]
        limits = r.choice((None, None, {"freshMs": str(DAY), "idleMs": str(HALF)}, {"idleMs": "0"}, {"idleMs": str(20 * DAY), "reason": "slow lanes"},
                           {"freshMs": str(r.choice((2, 3)) * DAY), "reason": "few traders"}))
        subjects = [{"id": "faction:lantern"}, {"id": "player:pilot-1", "actor": "pilot-1"}, {"id": "station:aurora", "place": "aurora"}, {"id": "player:pilot-9", "actor": "pilot-9"}]
        out = {"format": "gaiap-policy/1", "entity": "lantern", "period": period, "prior": prior, "pools": r.choice(("place", "place", "entity")),
               "materiality": r.choice(("0", "10", "100", "1000", "100000")), "purposes": purposes, "places": places, "parties": parties, "uses": uses, "quotes": quotes,
               "keep": r.choice(([], [{"item": "water", "place": "aurora", "units": "10"}])), "public": r.choice((None, {"subjects": subjects}, {"subjects": subjects, **self.bridge(subjects)}))}
        if limits:
            out["limits"] = limits
        return json.dumps(out) + "\n"


def move(amount, unit, a, b, basis="observed"):
    return {"unit": unit, "amount": str(amount), "from": a, "to": b, "basis": basis, "clears": None}


def end(account, **at):
    return {"account": account, **at}


class Story(Maker):
    sloppy, bare, crowd = 0.01, 0.02, PARTIES

    def __init__(self, seed):
        super().__init__(seed)
        self.stock, self.cash, self.clock = {(item, place): [0, 0, 0] for item in ITEMS for place in PLACES[:2]}, 0, 0
        self.jobs, self.sales, self.loans, self.assets, self.asks, self.debts, self.pledged, self.bills, self.parcels, self.pots, self.gifts, self.parted = ([] for _ in range(12))
        if self.r.random() < 0.3:
            self.span = self.r.choice((20, 40)) * HALF
            self.start = self.r.choice((0, 1, 3)) * self.span
            self.end = self.start + self.span
            self.known, self.last = self.end + self.r.choice((0, 0, 6)) * HALF, self.end + 4 * HALF

    def put(self, kind, moves, at=None, late=(0, 0, 0, HALF), after=0, **more):
        moves = [m for m in moves if m["amount"] != "0"]
        proof = more.pop("proof", None)
        row = self.add(kind, moves, at={k: v for k, v in (at or {}).items() if v}, time=more.pop("time", self.clock), admitted=max(self.clock + self.r.choice(late), after),
                       evidence=proof if proof is not None else [] if self.r.random() < self.bare else [f"proof-{len(self.rows)}"], **more)
        self.note_open(row)
        return row

    def goods(self, item, units, blank, a, b):
        return [move(units, f"item:{item}", a, b), move(blank, f"unpriced:{item}", a, b)]

    def take(self, key, units):
        have = self.stock[key]
        parts = [units, share(have[1], units, have[0]), share(have[2], units, have[0])]
        self.stock[key] = [a - b for a, b in zip(have, parts)]
        return parts[1:]

    def give(self, key, units, cost, blank):
        self.stock[key] = [a + b for a, b in zip(self.stock[key], (units, cost, blank))]

    def shelf(self, key):
        return end("held:free", place=key[1], lot=None), end("asset:stock", place=key[1], item=key[0], lot=None)

    def about(self):
        return {"purpose": self.r.choice(PURPOSES), "party": self.r.choice(self.crowd), "actor": self.r.choice(ACTORS)}

    def buys(self, key=None, party=None, most=12):
        r, key = self.r, key or self.r.choice(list(self.stock))
        units, price = r.randrange(1, most + 1), r.randrange(1, 20)
        shelf, stock = self.shelf(key)
        if self.cash < units * price or not party and r.random() < 0.2:
            return self.loots(key, units)
        self.cash -= units * price
        self.give(key, units, units * price, 0)
        at = {**self.about(), **({"party": party} if party else {})}
        self.put("buy", [move(units * price, "cr", end("asset:cash", place="treasury"), stock), *self.goods(key[0], units, 0, end("in:bought", place=key[1]), shelf)], at=at)

    def spreads(self):
        r, key = self.r, self.r.choice(self.filled() or [None])
        if key is None:
            return self.buys()
        (item, place), units = key, r.randrange(1, self.stock[key][0] + 1)
        (cost, blank), (shelf, stock) = self.take(key, units), self.shelf(key)
        way = r.choice(("carry", "carry", "use", "lose", "give", "share", "send-back"))
        if way == "carry":
            there = (item, r.choice(PLACES[:2]))
            self.give(there, units, cost, blank)
            shelves = self.shelf(there)
            self.put("carry", [*self.goods(item, units, blank, shelf, end("held:transit", place="hold:kestrel")), *self.goods(item, units, blank, end("held:transit", place="hold:kestrel"), shelves[0]),
                               move(cost, "cr", stock, shelves[1], "allocated")])
        elif way == "send-back":
            self.cash += cost
            self.put("send-back", [*self.goods(item, units, blank, shelf, end("in:bought", place=place)), move(cost, "cr", stock, end("asset:cash", place="treasury"))], at=self.about())
        else:
            gone, booked = {"use": ("out:used", "expense:supplies"), "lose": ("out:lost", "expense:loss"), "give": ("out:given", "expense:aid"), "share": ("out:given", "equity:distributed")}[way]
            self.put(way, [*self.goods(item, units, blank, shelf, end(gone, place=place)), move(cost, "cr", stock, end(booked, place=place, item=item), "allocated")], at=self.about())

    def passes_on(self):
        key = self.r.choice(list(self.stock))
        self.buys(key, self.r.choice([p for p in self.crowd if p]), most=6)
        for _ in range(self.r.choice((1, 2, 3))):
            self.r.choice((self.spreads, self.begins, self.yields, lambda: self.sells(key if self.stock[key][0] else None)))()

    def loots(self, key, units):
        self.give(key, units, 0, units)
        self.put("loot", self.goods(key[0], units, units, end("in:looted", place=key[1]), self.shelf(key)[0]), at=self.about())

    def works(self):
        key, spare = self.r.choice(list(self.stock)), self.jobs
        self.loots(key, self.r.randrange(2, 12))
        self.jobs = []
        self.begins(key[1])
        made = self.yields()
        self.jobs = spare
        for item in made:
            self.sells((item, key[1]))

    def filled(self):
        return [key for key, (units, _, _) in self.stock.items() if units > 0]

    def begins(self, place=None):
        r, place = self.r, place or self.r.choice(PLACES[:2])
        keys = [key for key in self.filled() if key[1] == place]
        if not keys:
            return self.buys()
        job = {"lot": f"job:{len(self.rows)}", "place": place, "cost": 0, "inputs": [], "purpose": r.choice(PURPOSES), "stands": r.choice(("held:reserved", "held:job", "aside", "aside", "pooled", "pooled", "pooled")),
               "makes": [(item, r.choice((1, 1, 2, 3, 9))) for item in r.sample(ITEMS, r.choice((0, 1, 1, 2)))], "owed": r.choice((0, 0, r.randrange(1, 30))), "busy": r.choice((None, None, f"ship-{len(self.rows)}"))}
        waits = job["stands"] in ("aside", "pooled")
        stands = end("held:reserved" if waits else job["stands"], place=place)
        moves = [move(1, "count", end("memo:contra"), end("memo:open:job")), *self.marks(job, end("memo:contra"), True)]
        for key in r.sample(keys, min(len(keys), r.choice((1, 2)))):
            units = r.randrange(1, self.stock[key][0] + 1)
            cost, blank = self.take(key, units)
            shelf, stock = self.shelf(key)
            keeps = end("asset:stock", place=place, item=key[0]) if job["stands"] == "aside" else end("asset:wip", place=place)
            moves += [*self.goods(key[0], units, blank, shelf, stands), move(0 if job["stands"] == "pooled" else cost, "cr", stock, keeps)]
            job["inputs"].append((key[0], units, blank, cost))
            job["cost"] += cost
        self.jobs.append(job)
        self.put("begin", moves, at={k: job[k] for k in ("lot", "place", "purpose")})

    def marks(self, job, contra, begins):
        said = [(1, "count", f"memo:open:busy lot={job['busy']}")] if job["busy"] else []
        said += [(units, f"item:{item}", "memo:open:product") for item, units in job["makes"]] + [(job["owed"], "cr", "memo:committed")]
        out = []
        for size, unit, word in said:
            account, _, lot = word.partition(" lot=")
            mine = {"lot": lot} if lot else {}
            a, b = {**contra, **mine}, end(account, **mine)
            out.append(move(size, unit, *((a, b) if begins else (b, a)), "agreed"))
        return out

    def feeds(self):
        r, ready = self.r, [job for job in self.jobs if job["stands"] in ("aside", "pooled")]
        if not ready:
            return self.begins()
        self.feed(r.choice(ready))

    def feed(self, job):
        r, place, moves = self.r, job["place"], []
        own = {"lot": None} if job["stands"] == "pooled" else {}
        for item, units, blank, cost in job["inputs"]:
            moves += [*self.goods(item, units, blank, end("held:reserved", place=place), end("held:job", place=place)), move(cost, "cr", end("asset:stock", place=place, item=item, **own), end("asset:wip", place=place))]
        paid = min(r.randrange(0, job["owed"] + 1), self.cash)
        if paid:
            moves += [move(paid, "cr", end("asset:cash", place="treasury", lot=None), end("asset:wip:fee", place=place)), move(paid, "cr", end("memo:committed"), end("memo:contra"), "agreed")]
        self.cash, job["owed"], job["cost"], job["stands"], job["paid"] = self.cash - paid, job["owed"] - paid, job["cost"], "held:job", paid
        self.put("use", moves, at={k: job[k] for k in ("lot", "place", "purpose")})

    def yields(self):
        r = self.r
        if not self.jobs:
            return self.begins()
        job = r.choice(self.jobs)
        if job["stands"] in ("aside", "pooled"):
            self.feed(job)
        self.jobs.remove(job)
        place, cost, moves = job["place"], job["cost"], self.marks(job, end("memo:contra"), False)
        moves.append(move(job.get("paid", 0), "cr", end("asset:wip:fee", place=place), end("expense:waste", place=place)))
        for item, units, blank, _ in job["inputs"]:
            moves += self.goods(item, units, blank, end(job["stands"], place=place), end("out:spent", place=place))
        made = r.sample(ITEMS, r.choice((0, 1, 1, 1, 2)))
        whole = max((-(-10 * blank // units) for _, units, blank, _ in job["inputs"]), default=0)
        for i, item in enumerate(made):
            units, part = r.randrange(1, 10), cost if i == len(made) - 1 else cost // 2
            blank = -(-units * whole // 10)
            shelf, stock = self.shelf((item, place))
            moves += [*self.goods(item, units, blank, end("in:made", place=place), shelf), move(part, "cr", end("asset:wip", place=place), stock, "allocated")]
            self.give((item, place), units, part, blank)
            cost -= part
        moves += [move(cost, "cr", end("asset:wip", place=place), end("expense:waste", place=place)), move(1, "count", end("memo:open:job"), end("memo:contra"))]
        self.put("yield", moves, at={k: job[k] for k in ("lot", "place", "purpose")})
        return made

    def sells(self, key=None, lot=None):
        r, keys = self.r, self.filled()
        if not keys:
            return self.buys()
        key = key or r.choice(keys)
        units, price, at = r.randrange(1, self.stock[key][0] + 1), r.randrange(1, 40), {**self.about(), **({"lot": lot} if lot else {})}
        cost, blank = self.take(key, units)
        self.cash += units * price
        dues = [move(due, "cr", end("asset:cash", place="treasury", lot=None), end(f"expense:{word}", place=key[1])) for word in ("fee", "tax") if (due := r.choice((0, 0, r.randrange(0, 1 + units * price // 3))))]
        self.cash -= sum(int(m["amount"]) for m in dues)
        row = self.put("sell", self.sale(key, units, price * units, cost, blank) + dues, at=at)
        self.sales.append([row, key, units, price * units, cost, blank, at])

    def sale(self, key, units, paid, cost, blank, back=False):
        shelf, stock = self.shelf(key)
        gone = {"place": key[1], "item": key[0]}
        pairs = [move(paid, "cr", end("revenue:goods", **gone), end("asset:cash", place="treasury")), *self.goods(key[0], units, blank, shelf, end("out:sold", place=key[1])),
                 move(cost, "cr", stock, end("expense:goods", **gone), "allocated")]
        return [{**m, "from": m["to"], "to": m["from"]} for m in pairs] if back else pairs

    def returns(self):
        r = self.r
        live = [s for s in self.sales if s[2] and s[0]["effectiveMs"] and s[0]["admittedMs"] and self.cash >= s[3]]
        if not live:
            return self.sells()
        sold = r.choice(live)
        row, key, units, paid, cost, blank, at = sold
        back = r.randrange(0, units + 1)
        parts = [back, *(share(v, back, units) for v in (paid, cost, blank))] if back else [0, r.randrange(0, paid) + 1 if paid else 0, 0, 0]
        if not any(parts):
            return self.sells()
        self.cash -= parts[1]
        self.give(key, parts[0], parts[2], parts[3])
        if r.random() < 0.4:
            self.put("buy", self.sale(key, *parts, back=True), at=at)
            sold[2:6] = [a - b for a, b in zip(sold[2:6], parts)]
            return
        made = self.put("sell", self.sale(key, *parts, back=True), at=at, time=int(row["effectiveMs"]), corrects=row["id"], revision=row["revision"] + 1, after=int(row["admittedMs"]))
        sold[0], sold[2:6] = made, [a - b for a, b in zip(sold[2:6], parts)]

    def buys_back(self):
        live = [s for s in self.sales if s[2] and s[6]["party"]]
        if not live:
            return self.sells()
        sold = self.r.choice(live)
        self.buys(sold[1], sold[6]["party"], most=sold[2] + 1)

    def serves(self):
        paid, at = self.r.randrange(1, 60), {**self.about(), "place": self.r.choice(PLACES[:2])}
        self.cash += paid
        self.put("serve", [move(paid, "cr", end(self.r.choice(SERVICES)), end("asset:cash", place="treasury"))], at=at)

    def retypes(self):
        r, done = self.r, {row["corrects"] for row in self.rows}
        plain = [row for row in self.rows if row["id"] not in done and row["kind"] in ("serve", "spend") and None not in (row["effectiveMs"], row["admittedMs"])]
        if not plain:
            return
        prior = r.choice(plain[-6:])
        parts = [(int(m["amount"]), m) for m in prior["moves"]]
        back = [{**m, "amount": str(amount if whole else max(1, amount // 3)), "from": m["to"], "to": m["from"], "basis": r.choice((m["basis"], "asserted"))} for whole in (r.random() < 0.6,) for amount, m in parts]
        for m in back:
            self.cash += int(m["amount"]) * ((m["to"]["account"] == "asset:cash") - (m["from"]["account"] == "asset:cash"))
        self.put(prior["kind"], back, at=prior["at"], time=int(prior["effectiveMs"]), corrects=prior["id"], revision=prior["revision"] + 1, after=int(prior["admittedMs"]), proof=self.proof_again(prior))

    def equips(self, key=None, party=None):
        r, key = self.r, key or self.r.choice(ITEMS)
        if self.assets and party is None and r.random() < 0.6:
            return self.parts_with(self.assets.pop(r.randrange(len(self.assets))))
        paid, lot, place = min(r.randrange(0, 60), self.cash), r.choice(("ship:lamp", "ship", "hall", "shipyard")) + f"-{len(self.rows)}", r.choice(PLACES[:2])
        self.cash -= paid
        way, purse = "in:bought" if party else r.choice(("in:bought", "in:made")), end("asset:cash", place="treasury")
        asset = {"lot": lot if r.random() < 0.85 else None, "place": place, "item": key, "paid": paid, "lost": 0, "actor": r.choice(ACTORS)}
        self.assets.append(asset)
        self.put("equip", [move(paid, "cr", purse, end("asset:plant")), move(1, f"item:{key}", end(way), end("held:service"))], at={**{k: asset[k] for k in ("lot", "place", "item", "actor")}, "party": party or r.choice(self.crowd) if way == "in:bought" else None})

    def parts_with(self, asset):
        r, at, whole = self.r, {k: asset[k] for k in ("lot", "place", "item", "actor")}, asset["paid"]
        kept, purse = end("held:service"), end("asset:cash", place="treasury")
        if r.random() < 0.4:
            price, party = r.randrange(0, 80), r.choice(self.crowd)
            self.cash += price
            self.parted.append((asset["item"], party))
            covered = min(price, whole)
            return self.put("sell", [move(1, f"item:{asset['item']}", kept, end("out:sold")), move(covered, "cr", end("asset:plant"), purse), move(price - covered, "cr", end("revenue:gain"), purse),
                                     move(whole - covered, "cr", end("asset:plant"), end("expense:impairment"))], at={**at, "party": party})
        fate = r.choice(FATES)
        loss = end("expense:loss" + (f":{fate}" if fate else ""))
        self.put("lose", [move(1, f"item:{asset['item']}", kept, end("out:lost")), move(whole, "cr", end("asset:plant"), loss)], at=at)

    def comes_home(self):
        return self.equips(*self.parted.pop()) if self.parted else self.equips()

    def tends(self):
        r = self.r
        if not self.assets:
            return self.equips()
        asset = r.choice(self.assets)
        at, worth, loss = {k: asset[k] for k in ("lot", "item", "actor")}, end("asset:plant", place=asset["place"]), end("expense:impairment", place=asset["place"])
        if r.random() < 0.4:
            old, asset["place"] = asset["place"], PLACES[1 - PLACES.index(asset["place"])]
            return self.put("move", [move(asset["paid"], "cr", worth, end("asset:plant", place=asset["place"])), move(1, f"item:{asset['item']}", end("held:service", place=old), end("held:service", place=asset["place"]))], at=at)
        back = asset["lost"] and r.random() < 0.3
        amount = r.randrange(1, (asset["lost"] if back else asset["paid"]) + 1) if back or asset["paid"] else 0
        asset["paid"], asset["lost"] = (asset["paid"] + amount, asset["lost"] - amount) if back else (asset["paid"] - amount, asset["lost"] + amount)
        if amount:
            self.put("write-down", [move(amount, "cr", *((loss, worth) if back else (worth, loss)), "estimated")], at=at)

    def clocks(self):
        r = self.r
        act = r.choice(("time:work", "time:work", "time:travel", "time:wait", "time:idle", "time:offline"))
        self.put("log", [move(r.randrange(1, 90_000), "ms", end("time:available"), end(act))], at={"actor": r.choice(ACTORS), "purpose": r.choice(PURPOSES) if act == "time:work" else None})

    def lists(self):
        r = self.r
        if self.asks and r.random() < 0.7:
            return self.sells(lot=self.asks[-1])
        self.asks.append(f"ask-{len(self.rows)}")
        self.put("ask", [move(1, "count", end("memo:contra"), end("memo:open:ask"))], at={"lot": self.asks[-1], "place": r.choice(PLACES[:2])})

    def spends(self):
        paid = min(self.r.randrange(1, 40), self.cash)
        self.cash -= paid
        if paid:
            self.put("spend", [move(paid, "cr", end("asset:cash", place="treasury"), end(self.r.choice(("expense:fuel", "expense:upkeep", "expense:labor", "expense:loss"))))],
                     at={**self.about(), "place": self.r.choice(PLACES[:2])})

    def promises(self):
        r = self.r
        word, stated = r.choice(("contract", "custody", "uncertain")), r.choice(("memo:exposed", "memo:committed", "memo:promised", None, None))
        moves = [move(1, "count", end("memo:contra"), end(f"memo:open:{word}"))]
        if word == "custody":
            moves.append(move(r.randrange(1, 9), "item:plate", end("custody:owner"), end("held:custody")))
        if stated and word != "uncertain":
            moves.append(move(r.randrange(1, 90), "cr", end("memo:contra"), end(stated)))
        self.put("promise", moves, at={"lot": f"deal-{len(self.rows)}", "place": r.choice(PLACES[:2]), **self.about()})

    def lends(self):
        r, purse = self.r, end("asset:cash", place="treasury")
        live = [loan for loan in self.loans if loan["owed"] or loan["charged"]]
        paid = min(r.randrange(1, 60), self.cash)
        if live and r.random() < 0.7:
            return self.goes_on(r.choice(live), paid, purse)
        if not paid:
            return self.serves()
        settled = [loan["party"] for loan in self.loans if not loan["owed"] and loan["party"]]
        loan = {"lot": f"loan-{len(self.rows)}", "party": r.choice(settled if settled and r.random() < 0.7 else self.crowd), "owed": paid, "charged": 0, "account": r.choice(("asset:lent", "asset:lent", "asset:advance"))}
        self.cash -= paid
        self.loans.append(loan)
        self.put("lend", [move(paid, "cr", purse, end(loan["account"])), *self.falls_due(0.6)], at={"lot": loan["lot"], "party": loan["party"]})

    def lends_again(self):
        r, purse = self.r, end("asset:cash", place="treasury")
        live = [loan for loan in self.loans if loan["owed"] and loan["account"] == "asset:lent"]
        if not live:
            return self.lends()
        old, fresh = r.choice(live), min(r.randrange(1, 60), self.cash)
        back = r.randrange(1, old["owed"] + 1)
        new = {**old, "lot": f"loan-{len(self.rows)}", "owed": fresh, "charged": 0}
        give = lambda: fresh and self.put("lend", [move(fresh, "cr", purse, end("asset:lent"))], at={"lot": new["lot"], "party": new["party"]})
        take = lambda: self.put("receive", [move(back, "cr", end("asset:lent"), purse)], at={"lot": old["lot"], "party": old["party"]})
        for step in r.sample((give, take), 2):
            step()
            self.clock += r.choice((0, 1, 5, 8)) * DAY // 4
        old["owed"], self.cash = old["owed"] - back, self.cash + back - fresh
        self.loans += [new] if fresh else []

    def falls_due(self, chance):
        if self.r.random() > chance:
            return []
        return [move(max(self.clock + self.r.choice((-3, 0, 2, 8, 30, 90)) * DAY, 1), "clock", end("memo:contra"), end("memo:due"), "agreed")]

    def goes_on(self, loan, paid, purse):
        r, at, body, rent = self.r, {"lot": loan["lot"], "party": loan["party"]}, end(loan["account"]), end("asset:receivable")
        step = r.choice(("more", "charge", "charge", "pay-interest", "pay-interest", "pay-part", "pay-part", "pay-all", "rename", "rename", "word"))
        if step == "more" and paid:
            self.cash -= paid
            loan["owed"] += paid
            self.put("lend", [move(paid, "cr", purse, body)], at=at)
        elif step == "more":
            self.serves()
        elif step == "charge":
            rate = r.randrange(1, 9)
            loan["charged"] += rate
            self.put("charge", [move(rate, "cr", end("revenue:interest"), rent, "agreed")], at=at)
        elif step == "rename":
            fresh = {**loan, "lot": f"loan-{len(self.rows)}", "party": r.choice((loan["party"], r.choice(self.crowd)))}
            loan["owed"], loan["charged"] = 0, 0
            self.loans.append(fresh)
            other = {"lot": fresh["lot"], "party": fresh["party"]}
            moves = [move(size, "cr", {**kept, **at}, {**kept, **other}, r.choice(("agreed", "asserted"))) for kept, size in ((body, fresh["owed"]), (rent, fresh["charged"]))]
            self.put("agree", [*moves, *[{**m, "from": {**m["from"], **other}, "to": {**m["to"], **other}} for m in self.falls_due(0.4)]])
        elif step == "word":
            self.put("write", [move(1, "count", end("memo:contra"), end("memo:open:contract"), r.choice(("agreed", "asserted")))], at=at)
        else:
            principal = {"pay-interest": 0, "pay-part": loan["owed"] // 2, "pay-all": loan["owed"]}[step]
            interest = loan["charged"] if step != "pay-part" or r.random() < 0.5 else loan["charged"] // 2
            loan["owed"], loan["charged"], self.cash = loan["owed"] - principal, loan["charged"] - interest, self.cash + principal + interest
            if principal + interest:
                self.put("receive", [move(principal, "cr", body, purse), move(interest, "cr", rent, purse)], at=at)

    def borrows(self):
        r, purse, live = self.r, end("asset:cash", place="treasury"), [debt for debt in self.debts if debt["owed"]]
        if live and self.cash and r.random() < 0.4:
            debt = r.choice(live)
            back = min(r.choice((debt["owed"], r.randrange(1, debt["owed"] + 1))), self.cash)
            debt["owed"], self.cash = debt["owed"] - back, self.cash - back
            return self.put("repay", [move(back, "cr", purse, end("liability:borrowed"))], at={"lot": debt["lot"], "party": debt["party"]})
        debt = {"lot": f"debt-{len(self.rows)}", "party": r.choice(self.crowd), "owed": r.randrange(1, 90)}
        self.debts.append(debt)
        self.cash += debt["owed"]
        self.put("borrow", [move(debt["owed"], "cr", end("liability:borrowed"), purse)], at={"lot": debt["lot"], "party": debt["party"]})
        self.pledges()

    def pledges(self):
        r, contra = self.r, end("memo:contra")
        if self.pledged and r.random() < 0.3:
            account, at = self.pledged.pop(r.randrange(len(self.pledged)))
            return self.put("release", [move(1, "count", end(account), contra, "agreed")], at=at)
        behind, word = (self.debts, "exposed") if r.random() < 0.6 else (self.loans, "claimed")
        if not behind:
            return self.borrows()
        debt = r.choice(behind[-2:])
        own = [asset["lot"] for asset in self.assets if asset["lot"]] or [f"ship:lamp-{len(self.rows)}"]
        thing = r.choice(own) if word == "exposed" else r.choice(("skiff-1", "skiff-2"))
        account, at = f"memo:{word}:pledge:{debt['lot']}" if r.random() < 0.95 else f"memo:{word}:pledge", {"lot": thing, "party": debt["party"]}
        self.pledged.append((account, at))
        self.put("pledge", [move(1, "count", contra, end(account), "agreed")], at=at)

    def somebody(self):
        return self.r.choice([p for p in self.crowd if p] * 4 + [None])

    def sells_on_credit(self):
        r, way, purse = self.r, self.r.choice(("goods", "goods", "service", "ship")), end("asset:cash", place="treasury", lot=None)
        bill = {"lot": f"bill-{len(self.rows)}", "party": self.somebody()}
        at, claim = {**self.about(), "party": bill["party"], "place": r.choice(PLACES[:2])}, end("asset:receivable", **bill)
        paid, gone, rest = r.randrange(1, 90), end("revenue:service"), []
        if way == "goods" and self.filled():
            key = r.choice(self.filled())
            units = r.randrange(1, self.stock[key][0] + 1)
            (cost, blank), (shelf, stock) = self.take(key, units), self.shelf(key)
            gone, at["place"] = end("revenue:goods", item=key[0]), key[1]
            rest = [*self.goods(key[0], units, blank, shelf, end("out:sold")), move(cost, "cr", stock, end("expense:goods", item=key[0]), "allocated")]
        if way == "ship" and self.assets:
            asset = self.assets.pop(r.randrange(len(self.assets)))
            gone, covered = end("revenue:gain"), min(paid, asset["paid"])
            at.update({k: asset[k] for k in ("lot", "place", "item")})
            rest = [move(1, f"item:{asset['item']}", end("held:service"), end("out:sold")), move(covered, "cr", end("asset:plant"), claim), move(asset["paid"] - covered, "cr", end("asset:plant"), end("expense:impairment"))]
            paid -= covered
            bill["owed"] = covered
        down = r.choice((0, 0, paid // 3))
        bill["owed"] = bill.get("owed", 0) + paid - down
        self.cash += down
        self.bills.append(bill)
        self.put("sell", [move(paid - down, "cr", gone, claim), move(down, "cr", gone, purse), *rest], at=at)

    def collects(self):
        r, live = self.r, [bill for bill in self.bills if bill["owed"]]
        if not live:
            return self.sells_on_credit()
        bill, how = r.choice(live), r.choice(("pay", "pay", "pay", "pay", "doubt", "forget", "again"))
        size, claim = r.choice((bill["owed"], r.randrange(1, bill["owed"] + 1))), end("asset:receivable")
        at = {k: bill[k] for k in ("lot", "party")}
        if how == "doubt":
            return self.put("doubt", [move(size, "cr", end("asset:allowance"), end("expense:credit"), "estimated")], at=at)
        bill["owed"] += size if how == "again" else -size
        if how == "again":
            return self.put("serve", [move(size, "cr", end("revenue:service", lot=None), claim)], at=at)
        if how == "pay":
            self.cash += size
        self.put("collect" if how == "pay" else "forget", [move(size, "cr", claim, end("asset:cash", place="treasury") if how == "pay" else end("expense:credit"))], at=at)

    def lodges(self):
        r, keys = self.r, self.filled()
        if self.parcels and r.random() < 0.5 or not keys:
            return self.fetches()
        key = r.choice(keys)
        units, at = r.randrange(1, self.stock[key][0] + 1), {"lot": f"parcel-{len(self.rows)}", "party": self.somebody(), "place": key[1]}
        (cost, blank), (shelf, stock) = self.take(key, units), self.shelf(key)
        self.parcels.append({**at, "key": key, "units": units, "cost": cost, "blank": blank})
        self.put("lodge", [*self.goods(key[0], units, blank, shelf, end("held:away")), move(cost, "cr", stock, end("asset:stock", item=key[0])), move(1, "count", end("memo:contra"), end("memo:open:parcel"))], at=at)

    def fetches(self):
        r = self.r
        if not self.parcels:
            return self.buys()
        parcel = r.choice(self.parcels)
        key, units = parcel["key"], r.choice((parcel["units"], r.randrange(1, parcel["units"] + 1)))
        parts = [units, *(share(parcel[k], units, parcel["units"]) for k in ("cost", "blank"))]
        for k, part in zip(("units", "cost", "blank"), parts):
            parcel[k] -= part
        done = [move(1, "count", end("memo:open:parcel"), end("memo:contra"))] if not parcel["units"] else []
        self.parcels = [p for p in self.parcels if p["units"]]
        self.give(key, *parts)
        shelf, stock = self.shelf(key)
        self.put("fetch", [*self.goods(key[0], units, parts[2], end("held:away"), shelf), move(parts[1], "cr", end("asset:stock", item=key[0]), stock), *done], at={k: parcel[k] for k in ("lot", "party", "place")})

    def escrows(self):
        r, purse = self.r, end("asset:cash", place="treasury", lot=None, party=None)
        if self.pots and r.random() < 0.5:
            pot = r.choice(self.pots)
            size = r.randrange(1, pot["held"] + 1)
            pot["held"], self.cash = pot["held"] - size, self.cash + size
            self.pots = [p for p in self.pots if p["held"]]
            return self.put("release", [move(size, "cr", end("asset:restricted"), purse)], at={k: pot[k] for k in ("lot", "party", "place")})
        size = min(r.randrange(1, 50), self.cash)
        if not size:
            return self.serves()
        pot = {"lot": f"escrow-{len(self.rows)}", "party": self.somebody(), "place": r.choice(PLACES[:2])}
        self.cash -= size
        self.pots.append({**pot, "held": size})
        self.put("escrow", [move(size, "cr", purse, end("asset:restricted"))], at=pot)

    def pays_in(self):
        r, purse, live = self.r, end("asset:cash", place="treasury"), [gift for gift in self.gifts if gift["left"]]
        if live and self.cash and r.random() < 0.4:
            gift = r.choice(live)
            size = min(r.randrange(1, gift["left"] + 1), self.cash)
            gift["left"], self.cash = gift["left"] - size, self.cash - size
            return self.put("pay-out", [move(size, "cr", purse, end(r.choice(("equity:contributed", "equity:distributed"))))], at={"party": gift["party"]})
        party, size, way = self.somebody(), r.randrange(1, 90), r.choice(("money", "money", "money", "goods", "goods", "aside"))
        self.gifts.append({"party": party, "left": size})
        if way == "goods":
            key, units = r.choice(list(self.stock)), r.randrange(1, 9)
            shelf, stock = self.shelf(key)
            self.give(key, units, size, 0)
            return self.put("pay-in", [move(size, "cr", end("equity:contributed", item=None), stock), move(units, f"item:{key[0]}", end("in:given", place=key[1]), shelf)], at={"party": party})
        if way == "aside":
            self.pots.append({"lot": f"escrow-{len(self.rows)}", "party": party, "place": "aurora", "held": size})
            return self.put("pay-in", [move(size, "cr", end("equity:contributed"), end("asset:restricted"))], at={k: self.pots[-1][k] for k in ("lot", "party", "place")})
        self.cash += size
        self.put("pay-in", [move(size, "cr", end("equity:contributed"), purse)], at={"party": party})

    def writes_down(self):
        r, live = self.r, [job for job in self.jobs if job["cost"] and job["stands"] == "held:job"]
        if live and r.random() < 0.4:
            job = r.choice(live)
            lost = r.randrange(1, job["cost"] + 1)
            job["cost"] -= lost
            return self.put("write-down", [move(lost, "cr", end("asset:wip", place=job["place"]), end("expense:impairment", place=job["place"]), "estimated")], at={"lot": job["lot"], "purpose": job["purpose"]})
        dear = [key for key in self.filled() if self.stock[key][1]]
        if not dear:
            return self.buys()
        item, place = key = r.choice(dear)
        contra, loss = end("asset:writedown", place=place, item=item), end("expense:impairment", place=place, item=item)
        lost = r.randrange(1, self.stock[key][1] + 1)
        self.put("write-down", [move(lost, "cr", *((contra, loss) if r.random() < 0.8 else (loss, contra)), "estimated")])

    def sets_aside(self):
        r, keys = self.r, self.filled()
        if not keys:
            return self.buys()
        key = r.choice(keys)
        units = r.randrange(1, self.stock[key][0] + 1)
        (cost, blank), (shelf, stock), lot = self.take(key, units), self.shelf(key), f"order-{len(self.rows)}"
        cost = r.choice((0, cost))
        self.put("set-aside", [*self.goods(key[0], units, blank, shelf, {**shelf, "account": r.choice(("held:reserved", "held:reserved", "held:transit", "held:away", "held:free")), "lot": lot}), move(cost, "cr", stock, {**stock, "lot": lot})],
                 at={"purpose": r.choice(PURPOSES)})

    def looks(self, key="any", error=0):
        key = self.r.choice([None, *self.stock]) if key == "any" else key
        size = max((self.stock[key][0] if key else self.cash) + error, 0)
        place, unit = (key[1], f"item:{key[0]}") if key else ("treasury", "cr")
        before = self.level.get(key, 0)
        self.level[key] = size
        contra, counted = end("memo:contra"), end("memo:counted")
        self.put("count", [move(1, "count", contra, counted), move(abs(size - before), unit, *((contra, counted) if size > before else (counted, contra)))],
                 at={"place": place, "item": key and key[0]})

    def visits(self):
        r, books, contra, counted = self.r, collections.Counter(), end("memo:contra"), end("memo:counted")
        for row in self.rows:
            for m in row["moves"]:
                for side, sign in (("from", -1), ("to", 1)):
                    books[cell_of(row["at"], m["unit"], m[side])] += sign * int(m["amount"])
        kept = {c: n for c, n in books.items() if n > 0 and c.lot}
        waits = [c for c in kept if of(c).code in ("held:reserved", "held:transit", "held:away", "asset:restricted") and (real(c) or c.unit == "cr")]
        inside = [c for c in kept if of(c).code == "held:job" and real(c)]
        makes = [c for c in kept if is_product(c)]
        rights = [c for c in kept if of(c).code == "asset:right"]
        jobs = [c for c in makes + inside if books[c._replace(account="memo:open:job", unit="count")] > 0 or c in inside]
        if not waits + inside + makes + rights:
            return self.sets_aside()
        c = r.choice(r.choice([row for row in (waits, inside, makes, rights, jobs) if row]))
        unit, at = c.unit, {"place": c.place or r.choice(PLACES[:2]), "lot": c.lot, "item": "berth" if c in rights else None if c.unit == "cr" else c.unit[5:]}
        moves = [move(1, "count", contra, counted)]
        if c in jobs and r.random() < 0.2:
            for d, n in kept.items():
                own = {"place": d.place or None, "lot": d.lot, "item": d.item or None}
                gone = "out:missing" if of(d).code == "held:job" else "equity:unidentified" if of(d).line == "work-in-progress" else "memo:contra" if of(d).code in ("memo:open", "memo:committed") else None
                if d.lot == c.lot and gone:
                    moves.insert(0, move(n, d.unit, end(d.account, **own), end(gone, **own), "unexplained" if gone != "memo:contra" else "agreed"))
            self.jobs = [job for job in self.jobs if job["lot"] != c.lot]
        elif c in waits + inside:
            size = max(sum(books[d] for d in waits + inside if (d.unit, d.lot, d.place) == (unit, c.lot, c.place)) + r.choice((0, 0, 0, 0, 0, -1, 1)), 0)
            before = self.level.get((unit, c.place, c.lot), 0)
            self.level[unit, c.place, c.lot] = size
            moves.append(move(abs(size - before), unit, *((contra, counted) if size > before else (counted, contra))))
        self.put("count", moves, at=at)

    def journal(self):
        r = self.r
        self.cash, moves = r.randrange(50, 400), []
        moves.append(move(self.cash, "cr", end("equity:opening"), end("asset:cash", place="treasury")))
        for key in r.sample(list(self.stock), 3):
            units, blank = r.randrange(1, 20), r.choice((0, 0, 1))
            shelf, stock = self.shelf(key)
            moves += [*self.goods(key[0], units, blank, end("in:opening", place=key[1]), shelf), move(units * 4, "cr", end("equity:opening"), stock)]
            self.give(key, units, units * 4, blank)
        self.put("open", moves, late=(0,))
        steps = (self.buys, self.buys, self.buys, self.begins, self.begins, self.feeds, self.yields, self.works, self.works, self.sells, self.sells, self.returns, self.buys_back, self.spreads, self.passes_on, self.passes_on,
                 self.serves, self.spends, self.retypes, self.reopens, self.promises, self.looks, self.visits, self.visits, self.writes_down, self.sets_aside, self.lends, self.lends, self.lends, self.lends_again, self.lends_again, self.borrows, self.pledges, self.sells_on_credit, self.sells_on_credit, self.collects, self.collects, self.lodges, self.escrows, self.pays_in, self.equips, self.equips, self.comes_home, self.tends, self.tends, self.lists, self.clocks)
        for moment in sorted(r.randrange(0, self.end + HALF) for _ in range(r.choice((5, 15, 30, 50)))):
            self.clock = moment
            r.choice(steps)()
        self.clock = self.end
        for _ in range(r.choice((0, 3, 9))):
            r.choice((self.looks, self.looks, self.visits))()
        for moment in sorted(self.end + r.randrange(1, DAY) for _ in range(r.choice((0, 0, 2, 5, 9)))):
            self.clock = moment
            r.choice((lambda: self.looks(error=r.choice((0, 0, 0, 0, 1, -1, 5))), self.visits, self.collects, self.fetches, self.escrows, self.pays_in, self.lends))()
        return "\n".join(json.dumps(row, separators=(",", ":")) for row in self.rows) + "\n"

    def policy(self):
        r, policy = self.r, json.loads(super().policy())
        kinds = ("related", "related", "related", "independent", "member", "member", "authority", "unknown")
        policy["parties"] = [{"id": p, "kind": r.choice(kinds)} for p in PARTIES if p and r.random() < 0.8]
        policy["quotes"] = [{"item": r.choice(ITEMS), "place": r.choice(PLACES[:2]), "side": r.choice(("bid", "ask")), "price": str(r.randrange(1, 40)),
                             "depth": r.choice(("2", "5", "50", None)), "atMs": str(r.randrange(0, self.end + HALF))} for _ in range(r.randrange(5, 40))] + self.nearby() + self.last_bids()
        offers = {(asset["item"], r.choice((asset["place"], None))) for asset in self.assets if r.random() < 0.6}
        policy["uses"] = [{"item": item, "place": place, "designation": "sale"} for item, place in sorted(offers, key=str)] + [u for u in policy["uses"] if (u["item"], u["place"]) not in offers]
        return json.dumps(policy) + "\n"

    def last_bids(self):
        r = self.r
        return [{"item": item, "place": place, "side": "bid", "price": str(r.randrange(1, 15)), "depth": r.choice(("2", "5", "50")), "atMs": str(self.end - r.randrange(0, HALF))}
                for item in ITEMS for place in PLACES[:2] if r.random() < 0.4]

    def nearby(self):
        r = self.r
        trades = [(m["unit"][5:], int(row["effectiveMs"])) for row in self.rows if row["effectiveMs"] and row["kind"] in ("buy", "sell", "equip") for m in row["moves"] if m["unit"].startswith("item:")]
        return [{"item": item, "place": r.choice(PLACES[:2]), "side": r.choice(("bid", "ask", "ask")), "price": str(r.randrange(1, 40)), "depth": r.choice(("1", "3", "50")),
                 "atMs": str(max(0, time + r.randrange(-3, 4) * HALF // 2))} for item, time in trades if r.random() < 0.5]


class Tidy(Story):
    sloppy, bare, crowd = 0, 0, PARTIES[:4]

    def looks(self, key="any", error=0):
        for key in (None, *self.stock):
            super().looks(key)

    def loots(self, key, units):
        self.cash += units
        self.put("receive", [move(units, "cr", end("equity:contributed"), end("asset:cash", place="treasury"))], at={"party": "pilot-1"})
        self.buys(key)

    def policy(self):
        r, policy = self.r, json.loads(super().policy())
        policy["parties"] = [{"id": p, "kind": "member" if p == "pilot-1" else r.choice(("independent", "independent", "autonomous", "authority", "related"))} for p in PARTIES if p]
        policy["quotes"] += [{"item": item, "place": place, "side": side, "price": str(price), "depth": "500", "atMs": str(self.end - 1)}
                             for item in ITEMS for place in PLACES[:2] for side, price in (("bid", r.randrange(15, 40)), ("ask", r.randrange(1, 15)))]
        policy["materiality"] = r.choice(("100", "10000"))
        for purpose in policy["purposes"]:
            purpose["goals"] = []
        return json.dumps(policy) + "\n"


class Tardy(Story):
    def __init__(self, seed):
        super().__init__(seed)
        r = self.r
        self.span = r.choice((1, 2, 6, 14, 14, 20)) * HALF
        self.start = r.choice((9, 16, 23, 40, 61)) * DAY
        self.end = self.start + self.span
        self.known, self.last = self.end + r.choice((0, 1, 1, 6)) * HALF, self.end + 4 * HALF

    def lags(self):
        r, week = self.r, max(self.span, 7 * DAY)
        item, place = r.choice(ITEMS[:2]), r.choice(PLACES[:2])
        at, size, purse = {**self.about(), "place": place}, r.choice((4, 10, 30)), end("asset:cash", place="treasury")
        shelf, stock = self.shelf((item, place))
        shapes = {"pay": lambda n: [move(n, "cr", purse, end(r.choice(("expense:fuel", "expense:upkeep"))))],
                  "earn": lambda n: [move(n, "cr", end("revenue:service"), purse)],
                  "judge": lambda n: [move(n, f"metric:{METRICS[0]}", end("outcome:measured"), end("outcome:achieved"))],
                  "use": lambda n: [move(n, f"item:{item}", shelf, end("out:used", place=place)), move(2 * n, "cr", stock, end("expense:supplies"))],
                  "borrow": lambda n: [move(n, "cr", end("liability:borrowed", party="vega", lot="loan-late"), purse)]}
        kind = r.choice(list(shapes))
        for back in range(3):
            self.clock = self.start - back * week - r.randrange(0, week)
            told = self.start - (self.start - self.clock) // self.span * self.span + self.known - self.end
            if self.clock > 0 and r.random() < 0.9:
                self.put(r.choice((kind,) * 9 + ("method",)), shapes[kind](max(1, r.choice((size, size, size + 1, size - 2, size // 12)))), at=at, late=(0,),
                         after=told + r.choice((0, 1, 1, 1, HALF, HALF, DAY)))

    def journal(self):
        lines = super().journal()
        told = len(self.rows)
        for _ in range(self.r.choice((1, 2, 4))):
            self.lags()
        return lines + "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in self.rows[told:])


class Owned(Story):
    sloppy, bare, crowd = 0, 0, PARTIES[:4]
    pockets = ("pilot-1", "lamp-1", "pilot-2", None)

    def __init__(self, seed):
        super().__init__(seed)
        self.losses, self.gaps, self.light = [], [], []

    def about(self):
        r = self.r
        return {"purpose": r.choice((*PURPOSES[:3], *PURPOSES)), "party": r.choice(self.crowd), "actor": r.choice(ACTORS)}

    def aimless(self):
        return {"purpose": self.r.choice((None, None, None, *PURPOSES[:2])), "actor": self.r.choice((None, *ACTORS))}

    def loses(self):
        r, keys = self.r, self.filled()
        if not keys:
            return self.buys()
        key = r.choice(keys)
        units = r.randrange(1, self.stock[key][0] + 1)
        (cost, blank), (shelf, stock), place = self.take(key, units), self.shelf(key), key[1]
        way = r.choice(("raid", "decay", "gone", "gone", "waste", "idle"))
        booked, went = {"raid": ("expense:loss:raid", "out:lost"), "decay": ("expense:loss", "out:lost"), "gone": ("equity:unidentified", "out:missing"), "waste": ("expense:waste", "out:lost"), "idle": ("expense:idle", "out:lost")}[way]
        moves = [move(cost, "cr", stock, end(booked, place=place, item=key[0]), "allocated"), *self.goods(key[0], units, blank, shelf, end(went, place=place))]
        row = self.put("lose", moves, at=self.aimless())
        (self.light if not cost else self.gaps if way == "gone" else self.losses).append([row, key, cost])

    def digs(self):
        r, key = self.r, self.r.choice(list(self.stock))
        units = r.randrange(1, 12)
        self.give(key, units, 0, units)
        self.put("mine", self.goods(key[0], units, units, end("in:mined", place=key[1]), self.shelf(key)[0]), at=self.about())

    def recovers(self):
        r = self.r
        if not self.losses:
            return self.loses()
        _, (item, place), cost = r.choice(self.losses)
        paid = r.randrange(1, cost + 1)
        self.cash += paid
        self.put("collect", [move(paid, "cr", end("revenue:recovery", item=item, place=place), end("asset:cash", place="treasury"))], at={**self.aimless(), "party": r.choice(self.crowd)})

    def finds(self):
        r = self.r
        if not self.gaps:
            return self.loses()
        gap = r.choice(self.gaps)
        row, (item, place), left = gap
        self.clock = max(self.clock, int(row["effectiveMs"]))
        size, open_end = r.randrange(1, left + 1), end("equity:unidentified", place=place, item=item, lot=None)
        gap[2] -= size
        self.gaps = [g for g in self.gaps if g[2]]
        self.stock[(item, place)][1] += size
        back = move(size, "cr", open_end, end("asset:stock", place=place, item=item, lot=None))
        if r.random() < 0.6:
            self.stock[(item, place)][1] -= size
            back["to"] = end("expense:loss:raid", place=place, item=item)
        self.put("classify", [{**back, "clears": f"{row['id']}:0"}], at=self.aimless(), after=int(row["admittedMs"]))

    def takes_back(self):
        r = self.r
        pile = r.choice((self.losses, self.light))
        if not pile:
            return self.loses()
        row, key, cost = pile.pop(r.randrange(len(pile)))
        self.put(row["kind"], [{**m, "from": m["to"], "to": m["from"]} for m in row["moves"]], at=row["at"], time=int(row["effectiveMs"]), corrects=row["id"], revision=row["revision"] + 1, after=int(row["admittedMs"]))
        back = {word: sum(int(m["amount"]) for m in row["moves"] if m["unit"].startswith(word)) for word in ("item:", "unpriced:")}
        self.give(key, back["item:"], cost, back["unpriced:"])

    def roams(self):
        r = self.r
        pocket, size = r.choice(self.pockets), r.randrange(1, 30)
        purse, till = end("asset:cash", place=pocket), end("asset:cash", place="treasury")
        way = r.choice(("fill", "burn", "burn", "burn", "short", "short", "two", "guest", "guest", "earn"))
        at = {"purpose": r.choice((None, None, *PURPOSES[:3])), "actor": r.choice((None, None, *ACTORS))}
        if way == "guest":
            return self.put("serve", [move(size % 4 + 1, f"metric:{r.choice(METRICS)}", end("outcome:measured"), end("outcome:achieved"))], at=at)
        size = min(size, max(self.cash, 1)) if way == "fill" else size
        self.cash = max(self.cash - size, 0) if way == "fill" else self.cash
        moves = {"fill": [move(size, "cr", till, purse)], "burn": [move(size, "cr", purse, end("expense:fuel"))], "short": [move(size, "cr", purse, end("equity:unidentified", place=pocket), "unexplained")],
                 "two": [move(size, "cr", purse, end("expense:fee")), move(size, "cr", end("asset:cash", place=r.choice(self.pockets)), end("expense:upkeep"))], "earn": [move(size, "cr", end("revenue:service"), purse)]}[way]
        self.put(way, moves, at=at)

    def journal(self):
        self.crowd = self.r.choice((PARTIES[:4], PARTIES))
        chosen = (self.loses, self.recovers, self.finds, self.takes_back, *[self.roams] * 4, self.buys, self.sells, self.digs, self.digs)
        usual, self.lends = self.lends, lambda: self.r.choice(chosen)()
        self.lends_again = self.borrows = self.pledges = self.promises = self.spends = self.buys_back = self.retypes = self.reopens = self.passes_on = self.lends
        text = super().journal()
        self.lends = usual
        return text

    def policy(self):
        r, policy = self.r, json.loads(super().policy())
        for purpose in policy["purposes"]:
            purpose["aim"] = r.choice(("earn", "earn", "earn", "serve"))
        policy["places"] = [p for p in policy["places"] if p["id"] not in ("pilot-1", "hold:kestrel")]
        policy["places"] += [{"id": "pilot-1", "parent": None, "kind": "pilot"}, {"id": "lamp-1", "parent": "pilot-1", "kind": "ship"}, *([{"id": "pilot-2", "parent": None, "kind": "pilot"}] if r.random() < 0.7 else [])]
        return json.dumps(policy) + "\n"


def make(seed):
    maker = (Maker, Story, Maker, Tidy, Tardy, Owned)[seed % 6](seed)
    return maker.journal(), maker.policy()


if __name__ == "__main__":
    for text in make(int(sys.argv[1])):
        print(text)
