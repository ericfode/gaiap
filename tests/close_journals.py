"""Random journals and policies of the Lantern world: python3 tests/close_journals.py SEED prints one pair"""

import json
import random
import sys

from close_reference import cell_of

HALF = 43_200_000
DAY = 2 * HALF
ITEMS = ("water", "ice", "plate")
PLACES = ("aurora", "borealis", "treasury", "hold:kestrel", None)
LOTS = ("job:1", "order-2", "ship:lamp-1", None, None)
PURPOSES = ("guest-water", "borealis-run", "plates", None)
ACTORS = ("pilot-1", "pilot-2", None)
PARTIES = ("guests", "vega", "kestrel", "lantern-works", "pilot-1", None)
METRICS = ("guests", "plates")
BASES = ("observed", "observed", "observed", "agreed", "allocated", "estimated", "asserted", "unexplained")
MONEY = ("asset:cash", "asset:cash", "asset:restricted", "asset:receivable", "asset:allowance", "asset:advance", "asset:lent", "asset:stock", "asset:stock", "asset:writedown",
         "asset:wip", "asset:plant", "asset:plant:building", "asset:wear", "asset:right", "liability:payable", "liability:deposit", "liability:unearned", "liability:tax",
         "liability:borrowed", "liability:interest", "liability:declared", "liability:provision", "equity:opening", "equity:contributed", "equity:distributed",
         "equity:unidentified", "revenue:goods", "revenue:service", "revenue:interest", "revenue:support", "revenue:grant", "revenue:recovery", "revenue:gain",
         "expense:goods", "expense:fuel", "expense:supplies", "expense:upkeep", "expense:labor", "expense:fee", "expense:freight", "expense:premium", "expense:wear",
         "expense:idle", "expense:waste", "expense:loss", "expense:shrinkage", "expense:impairment", "expense:credit", "expense:interest", "expense:tax",
         "expense:penalty", "expense:aid", "expense:other")
GOODS = ("held:free", "held:free", "held:free", "held:reserved", "held:transit", "held:job", "held:service", "held:away", "in:opening", "in:bought", "in:mined", "in:made",
         "in:salvaged", "in:looted", "in:given", "in:found", "out:sold", "out:used", "out:spent", "out:lost", "out:given", "out:missing")
FAMILIES = {
    "money": (MONEY, ("cr",)), "goods": (GOODS, tuple(f"item:{i}" for i in ITEMS)), "blank": (GOODS, tuple(f"unpriced:{i}" for i in ITEMS[:1])),
    "custody": (("held:custody", "custody:owner"), tuple(f"item:{i}" for i in ITEMS)),
    "time": (("time:available", "time:work", "time:travel", "time:wait", "time:idle", "time:offline"), ("ms",)),
    "operator": (("operator:budget", "operator:spent", "operator:imputed"), ("tokens", "micro_usd")),
    "outcome": (("outcome:measured", "outcome:achieved", "outcome:claimed"), tuple(f"metric:{m}" for m in METRICS)),
    "shares": (("holder:outstanding", "holder:register", "memo:contra"), ("share:lantern-a",)),
    "promise": (("memo:contra", "memo:committed", "memo:promised", "memo:claimed", "memo:exposed"), ("cr", "item:plate")),
    "work": (("memo:contra", "memo:open:job", "memo:open:claim"), ("count",)), "due": (("memo:contra", "memo:due"), ("clock",))}
WEIGHTS = {"money": 12, "goods": 8, "blank": 2, "custody": 1, "time": 2, "operator": 1, "outcome": 3, "shares": 1, "promise": 2, "work": 1, "due": 1}


class Maker:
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
        if corrects is None and r.random() < 0.06:
            clocks[r.randrange(3)] = None
        at = self.dims() if at is None else at
        moves = [m for m in moves if cell_of(at, m["unit"], m["from"]) != cell_of(at, m["unit"], m["to"])] or [self.fallback()]
        key = f"e{len(self.rows)}"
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
        self.add("trade", moves, at={k: v for k, v in self.dims().items() if k in ("purpose", "actor", "party")})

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
        row = self.add(r.choice((prior["kind"], "method")), moves, at=prior["at"], time=int(prior["effectiveMs"]), corrects=prior["id"], revision=prior["revision"] + 1, admitted=told)
        self.note_open(row)

    def fallback(self):
        return {"unit": "cr", "amount": "1", "from": {"account": "equity:contributed"}, "to": {"account": "asset:cash"}, "basis": "observed", "clears": None}

    def twin(self):
        if self.rows:
            row = self.r.choice(self.rows)
            if row["corrects"] is None and row["evidence"] and all(m["clears"] is None for m in row["moves"]):
                self.rows.append({**row, "id": f"e{len(self.rows)}"})
                self.note_open(self.rows[-1])

    def journal(self):
        r = self.r
        opening = [self.move("money", "observed") for _ in range(3)] + [self.move("goods", "observed") for _ in range(2)]
        for m in opening:
            m["from"] = {**m["from"], "account": "equity:opening" if m["unit"] == "cr" else "in:opening"}
            m["to"] = {**m["to"], "account": r.choice(("asset:cash", "asset:stock")) if m["unit"] == "cr" else "held:free"}
        self.add("open", opening, time=0, admitted=0)
        self.rows[0].update(effectiveMs="0", observedMs="0", admittedMs="0")
        steps = (self.anything, self.anything, self.trade, self.trade, self.count, self.clear, self.correct, self.twin)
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

    def policy(self):
        r = self.r
        period = {"fromMs": str(self.start), "toMs": str(self.end), "knownByMs": str(self.known)}
        prior = None
        shape = r.choice((None, "next", "next", "same", "gap"))
        if shape == "next" and self.start:
            prior = {"fromMs": str(self.start - self.span), "toMs": str(self.start), "knownByMs": str(min(self.start + r.choice((0, 1, 4)) * HALF, self.known))}
        if shape == "same" and self.known > self.end:
            prior = {**period, "knownByMs": str(self.end)}
        if shape == "gap" and self.start > self.span:
            prior = {"fromMs": "0", "toMs": str(self.span), "knownByMs": str(self.span)}
        goals = lambda: [{"metric": m, "amount": str(r.choice((1, 5, 20)))} for m in METRICS if r.random() < 0.5]
        tree = [("guest-water", None), ("borealis-run", "guest-water"), ("plates", None), ("unused", "plates")]
        purposes = [{"id": name, "parent": up, "title": name, "level": r.choice(("initiative", "project", "order", "standing")),
                     "aim": r.choice(("earn", "make", "serve")), "goals": goals(), "revisions": self.revisions()} for name, up in tree]
        if r.random() < 0.3:
            purposes = purposes[2:]
        places = [{"id": "aurora", "parent": "system-1", "kind": "station"}, {"id": "borealis", "parent": "aurora", "kind": "station"},
                  {"id": "system-1", "parent": None, "kind": "system"}, {"id": "treasury", "parent": None, "kind": "account"}]
        places = [p for p in places if r.random() < 0.8]
        kinds = ("self", "member", "related", "independent", "autonomous", "authority", "unknown")
        parties = [{"id": p, "kind": r.choice(kinds)} for p in PARTIES if p and r.random() < 0.7]
        uses = [{"item": i, "place": r.choice((None, "aurora", "borealis", "treasury")), "designation": r.choice(("supply", "sale", "keep"))} for i in ITEMS for _ in range(2) if r.random() < 0.6]
        quotes = [{"item": r.choice(ITEMS), "place": r.choice(("aurora", "borealis")), "side": r.choice(("bid", "ask")), "price": str(r.randrange(0, 30)),
                   "depth": r.choice((None, "0", "5", "50")), "atMs": str(max(self.end - r.randrange(-2, 7) * HALF // 2, 0))} for _ in range(r.randrange(0, 9))]
        limits = r.choice((None, None, {"freshMs": str(HALF), "idleMs": str(DAY)}, {"freshMs": "0", "idleMs": "0"}, {"idleMs": str(20 * DAY), "reason": "slow lanes"}))
        subjects = [{"id": "faction:lantern"}, {"id": "player:pilot-1", "actor": "pilot-1"}, {"id": "station:aurora", "place": "aurora"}, {"id": "player:pilot-9", "actor": "pilot-9"}]
        out = {"format": "gaiap-policy/1", "entity": "lantern", "period": period, "prior": prior, "pools": r.choice(("place", "place", "entity")),
               "materiality": r.choice(("0", "10", "100", "1000", "100000")), "purposes": purposes, "places": places, "parties": parties, "uses": uses, "quotes": quotes,
               "baseline": r.choice((None, {})), "public": r.choice((None, {"subjects": subjects}))}
        if limits:
            out["limits"] = limits
        return json.dumps(out) + "\n"


def make(seed):
    maker = Maker(seed)
    return maker.journal(), maker.policy()


if __name__ == "__main__":
    for text in make(int(sys.argv[1])):
        print(text)
