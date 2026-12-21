"""A second close in plain Python, written from docs/statement.md, to compare with gaiap close"""

import collections
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIMS = ("place", "item", "lot", "purpose", "actor", "party")
MARKS = dict(zip("pilqaw", DIMS))
BASES = ("observed", "agreed", "allocated", "estimated", "asserted", "unexplained")
CREDIT = ("liability", "equity", "revenue", "in")
DAY = 86_400_000
Class = collections.namedtuple("Class", "at code element line activity contra repeats takes")
Cell = collections.namedtuple("Cell", ("unit", "account") + DIMS)
Move = collections.namedtuple("Move", "amount a b basis clears")
Post = collections.namedtuple("Post", "entry move cell delta basis")
GROUPS = {"revenue": "sales services", "related-cost": "cost-of-sales",
          "operating-cost": "fuel supplies upkeep labor fees freight insurance depreciation idle-capacity waste uncollectible penalties aid-given other-costs",
          "impairment": "impairment", "loss": "casualties shrinkage", "recovery": "recoveries", "windfall": "grants disposal-gains",
          "finance": "finance-income finance-cost", "tax": "tax"}
GROUP = {line: name for name, lines in GROUPS.items() for line in lines.split()}
ACTIVITIES = {"Operating": "operating", "Investing": "investing", "Financing": "financing", "Unidentified": "unidentified", "Internal": "brought-in"}
AGES = (("day", DAY), ("three-days", 3 * DAY), ("week", 7 * DAY), ("month", 30 * DAY), ("older", None))
TIED = ("asset:restricted", "asset:wip", "held:reserved", "held:transit", "held:job", "held:away")
OURS = ("asset:receivable", "asset:advance", "asset:lent")


def read_chart():
    text = (ROOT / "crates/ledger/src/chart.rt").read_text()
    out = []
    for kind, code, rest in re.findall(r'^    (row|once|contra)\("([^"]+)", (.*)\),$', text, re.M):
        parts = [p.strip().strip('"') for p in rest.split(",")]
        if kind == "contra":
            line, activity, takes = parts
            element = "Asset"
        elif kind == "once":
            element, line, activity = parts
            takes = "pilqaw"
        else:
            element, line, activity, takes = parts
        out.append(Class(len(out), code, element.lower(), line, ACTIVITIES[activity], kind == "contra", kind != "once", takes))
    return out


CHART = read_chart()
BY_CODE = {c.code: c for c in CHART}
ORDER = list(ACTIVITIES.values())


def of(cell):
    return BY_CODE[":".join(cell.account.split(":")[:2])]


def head(c):
    return next(x.at for x in CHART if x.line == c.line and x.element == c.element)


def natural(element, amount):
    return -amount if element in CREDIT else amount


def big(value):
    return None if value is None else str(value)


def word(text):
    return text or None


class Entry:
    def __init__(self, row):
        at = {k: v for k, v in (row.get("at") or {}).items() if v}
        num = lambda key: None if row[key] is None else int(row[key])
        self.id, self.kind, self.corrects = row["id"], row["kind"], row["corrects"]
        self.effective, self.observed, self.admitted = num("effectiveMs"), num("observedMs"), num("admittedMs")
        self.evidence, self.at = row["evidence"], {d: at.get(d, "") for d in DIMS}
        self.moves = [Move(int(m["amount"]), self.cell(m["unit"], m["from"]), self.cell(m["unit"], m["to"]), m["basis"], m.get("clears")) for m in row["moves"]]
        first = lambda *times: next((t for t in times if t is not None), None)
        self.time = first(self.effective, self.observed, self.admitted)
        self.told = first(self.admitted, self.observed, self.effective)

    def cell(self, unit, end):
        takes = BY_CODE[":".join(end["account"].split(":")[:2])].takes
        dims = {d: (end[d] or "") if d in end else self.at[d] for d in DIMS}
        return Cell(unit, end["account"], *(dims[d] if any(MARKS[m] == d for m in takes) else "" for d in DIMS))

    def key(self):
        late = float("inf")
        return (late if self.time is None else self.time, late if self.told is None else self.told, self.id)


def ends(m):
    return ((m.a, -m.amount), (m.b, m.amount))


def is_open(cell):
    return of(cell).line == "unidentified"


def is_cash(cell):
    return of(cell).line in ("cash", "restricted")


def earning(cell):
    return of(cell).element in ("revenue", "expense")


def sort_key(cell):
    return (of(cell).at,) + tuple(cell)


class Look:
    def __init__(self, book, period):
        self.start, self.end, self.known = (int(period[k]) for k in ("fromMs", "toMs", "knownByMs"))
        seen = [e for e in book.entries if e.time is not None and e.told <= self.known and e.time <= self.end]
        self.before = [e for e in seen if e.time <= self.start]
        self.during = [e for e in seen if e.time > self.start]
        self.all = self.before + self.during
        self.book = book
        self.first, self.last = collections.Counter(), collections.Counter()
        self.debit, self.credit = collections.Counter(), collections.Counter()
        for e in self.all:
            for m in e.moves:
                for cell, delta in ends(m):
                    self.last[cell] += delta
                    if e in self.before:
                        self.first[cell] += delta
                    elif delta > 0:
                        self.debit[cell] += delta
                    else:
                        self.credit[cell] -= delta

    def turn(self, cell):
        return self.debit[cell] - self.credit[cell]

    def posts(self, entries, wanted):
        out = []
        for e in entries:
            for m in e.moves:
                for cell, delta in ends(m):
                    if wanted(cell):
                        basis = self.book.root(m)[1].basis if m.clears and is_open(cell) else m.basis
                        out.append(Post(e, m, cell, delta, basis))
        return out


class Book:
    def __init__(self, text, policy):
        rows, self.repeats = {}, 0
        for line in text.splitlines():
            row = json.loads(line)
            if row["id"] in rows:
                self.repeats += 1
            rows.setdefault(row["id"], row)
        self.entity, self.source, self.epoch = (next(iter(rows.values()))[k] for k in ("entity", "source", "epoch"))
        self.entries = sorted((Entry(r) for r in rows.values()), key=Entry.key)
        self.by_id = {e.id: e for e in self.entries}
        self.policy = policy
        self.cells = sorted({c for e in self.entries for m in e.moves for c in (m.a, m.b)}, key=sort_key)

    def root(self, m):
        name, at = m.clears.rsplit(":", 1)
        return self.by_id[name], self.by_id[name].moves[int(at)]


def followed(pairs):
    sums, order = collections.Counter(), {}
    for e, amount in pairs:
        sums[e.id] += amount
        order[e.id] = e
    ids = [e.id for e in sorted(order.values(), key=Entry.key) if sums[e.id]]
    return {"count": str(len(ids)), "entries": ids}


def measured(posts, sign=1, shifts=()):
    basis = collections.Counter()
    for p in posts:
        basis[p.basis] += sign * p.delta
    for old, new, amount in shifts:
        basis[old] -= amount
        basis[new] += amount
    out = {"basis": {b: str(basis[b]) for b in BASES}, "evidenced": str(sum(sign * p.delta for p in posts if p.entry.evidence))}
    out.update(followed((p.entry, p.delta) for p in posts))
    return out


def dims(cell):
    return {d: word(getattr(cell, d)) for d in DIMS}


def pair(then, now):
    return {"then": str(then), "now": str(now)}


class Close:
    def __init__(self, journal, policy):
        self.book, self.p = Book(journal, policy), policy
        self.now = Look(self.book, policy["period"])
        self.then = self.again = None
        if policy.get("prior"):
            q = policy["prior"]
            self.then = Look(self.book, q)
            self.again = Look(self.book, {**q, "knownByMs": policy["period"]["knownByMs"]})
        self.meets = bool(self.then) and self.then.end == self.now.start
        self.same = bool(self.then) and (self.then.start, self.then.end) == (self.now.start, self.now.end)

    def prior(self, measure):
        return pair(measure(self.then), measure(self.again)) if self.then else None

    def lines(self, elements, flows):
        now, out = self.now, []
        groups = collections.defaultdict(list)
        for c in self.book.cells:
            if of(c).element in elements:
                groups[(head(of(c)), c.unit)].append(c)
        for (at, unit), cells in sorted(groups.items()):
            c = CHART[at]
            sign = natural(c.element, 1)
            total = (lambda look: sign * sum(look.turn(x) for x in cells)) if flows else (lambda look: sign * sum(look.last[x] for x in cells))
            posts = now.posts(now.during if flows else now.all, lambda x: x in cells)
            shifts = []
            if not flows:
                for e in now.all:
                    for m in e.moves:
                        if m.clears:
                            root = self.book.root(m)[1]
                            end, signed = (root.b, m.amount) if is_open(root.a) else (root.a, -m.amount)
                            if end in cells:
                                shifts.append((root.basis, m.basis, sign * signed))
            live = (lambda look, x: look.turn(x) != 0) if flows else (lambda look, x: look.first[x] != 0 or look.last[x] != 0)
            detail = [x for x in cells if live(now, x)]
            stats = measured(posts, sign, shifts)
            moved = self.then and any(live(look, x) for look in (self.then, self.again) for x in cells)
            if stats["count"] == "0" and not detail and not moved:
                continue
            row = {"line": c.line, "element": c.element, "unit": unit}
            if flows:
                if c.element in ("revenue", "expense"):
                    row.update(group=GROUP[c.line], repeats=c.repeats)
                row["amount"] = str(total(now))
            else:
                contra = sum(now.last[x] for x in cells if of(x).contra) if any(x.contra and x.line == c.line for x in CHART) else None
                row.update(opening=str(sign * sum(now.first[x] for x in cells)), closing=str(total(now)), gross=str(total(now) - (contra or 0)), contra=big(contra))
            row["prior"] = self.prior(total)
            row.update(stats)
            row["detail"] = []
            for x in detail:
                part = {"account": x.account, **dims(x)}
                if flows:
                    part["amount"] = str(sign * now.turn(x))
                else:
                    part.update(opening=str(sign * now.first[x]), debits=str(now.debit[x]), credits=str(now.credit[x]), closing=str(sign * now.last[x]))
                part.update(followed((p.entry, p.delta) for p in posts if p.cell == x))
                row["detail"].append(part)
            out.append(row)
        return out

    def accumulated(self):
        now = self.now
        posts = now.posts(now.all, earning)
        total = lambda look: -sum(v for c, v in look.last.items() if earning(c))
        row = {"line": "result", "element": "equity", "opening": str(-sum(v for c, v in now.first.items() if earning(c))), "closing": str(total(now)),
               "gross": str(total(now)), "contra": None, "prior": self.prior(total), **measured(posts, -1), "detail": []}
        for account in sorted({c.account for c in self.book.cells if earning(c)}):
            mine = [c for c in self.book.cells if c.account == account]
            first, debit, credit = (sum(m[c] for c in mine) for m in (now.first, now.debit, now.credit))
            if first or debit or credit:
                row["detail"].append({"account": account, **{d: None for d in DIMS}, "opening": str(-first), "debits": str(debit), "credits": str(credit),
                                      "closing": str(-(first + debit - credit)), **followed((p.entry, p.delta) for p in posts if p.cell.account == account)})
        return row

    def net(self, look):
        sums = collections.Counter()
        for c in self.book.cells:
            if earning(c):
                sums["repeatable" if of(c).repeats else "once"] -= look.turn(c)
                sums[GROUP[of(c).line]] -= look.turn(c)
        return sums

    def result(self):
        brief = lambda look: {"repeatable": str(self.net(look)["repeatable"]), "once": str(self.net(look)["once"]),
                              "net": str(self.net(look)["repeatable"] + self.net(look)["once"])}
        return {**brief(self.now), "groups": [{"group": g, "amount": str(self.net(self.now)[g])} for g in GROUPS],
                "prior": {"then": brief(self.then), "now": brief(self.again)} if self.then else None}

    def flows(self, look):
        out = []
        for e in look.during:
            for m in e.moves:
                if is_cash(m.a) != is_cash(m.b):
                    own, other, signed = (m.b, m.a, m.amount) if is_cash(m.b) else (m.a, m.b, -m.amount)
                    out.append((e, own, other, signed, m.basis, signed > 0))
                elif m.clears and not is_cash(m.a):
                    source, root = self.book.root(m)
                    if source in look.during and is_cash(root.a) != is_cash(root.b):
                        own, was, now, signed = (root.b, root.a, m.a, m.amount) if is_cash(root.b) else (root.a, root.b, m.b, -m.amount)
                        out.append((e, own, was, -signed, root.basis, signed > 0))
                        out.append((e, own, now, signed, m.basis, signed > 0))
        return out

    def cash(self):
        key = lambda f: (ORDER.index(of(f[2]).activity), head(of(f[2])))
        sides = lambda flows: {"amount": str(sum(f[3] for f in flows)), "in": str(sum(f[3] for f in flows if f[5])), "out": str(-sum(f[3] for f in flows if not f[5]))}
        looks = [self.now] + ([self.then, self.again] if self.then else [])
        flows = {look: self.flows(look) for look in looks}
        out = []
        for k in sorted({key(f) for look in looks for f in flows[look]}):
            mine = [f for f in flows[self.now] if key(f) == k]
            sums = sides(mine)
            prior = self.prior(lambda look: sum(f[3] for f in flows[look] if key(f) == k))
            if sums["in"] == sums["out"] == "0" and (prior is None or prior == pair(0, 0)):
                continue
            c = CHART[k[1]]
            posts = [Post(f[0], None, f[2], f[3], f[4]) for f in mine]
            row = {"activity": ORDER[k[0]], "line": c.line, "element": c.element, **sums, "prior": prior, **measured(posts), "detail": []}
            for cell in sorted({f[2] for f in mine}, key=sort_key):
                part = [f for f in mine if f[2] == cell]
                if sides(part)["in"] != "0" or sides(part)["out"] != "0":
                    row["detail"].append({"account": cell.account, **dims(cell), **sides(part), **followed((f[0], f[3]) for f in part)})
            out.append(row)
        return out

    def liquidity(self):
        def figures(look):
            flows, own = self.flows(look), [c for c in self.book.cells if is_cash(c)]
            out = {"opening": str(sum(look.first[c] for c in own))}
            out.update({a: str(sum(f[3] for f in flows if of(f[2]).activity == a)) for a in ORDER})
            out["closing"] = str(sum(look.last[c] for c in own))
            out["free"] = str(sum(look.last[c] for c in own if of(c).line == "cash"))
            out["restricted"] = str(sum(look.last[c] for c in own if of(c).line == "restricted"))
            return out
        return {**figures(self.now), "prior": {"then": figures(self.then), "now": figures(self.again)} if self.then else None}

    def funds(self):
        now, flows, out = self.now, self.flows(self.now), []
        for c in (x for x in self.book.cells if is_cash(x)):
            received = sum(f[3] for f in flows if f[1] == c and f[5])
            paid = -sum(f[3] for f in flows if f[1] == c and not f[5])
            moved = sum(d for e in now.during for m in e.moves if is_cash(m.a) and is_cash(m.b) for x, d in ends(m) if x == c)
            if any((now.first[c], now.last[c], received, paid, moved)):
                free = of(c).line == "cash"
                out.append({"fund": "free" if free else "restricted", "place": word(c.place), "lot": word(c.lot), "party": word(c.party),
                            "opening": str(now.first[c]), "received": str(received), "paid": str(paid), "moved": str(moved), "closing": str(now.last[c]),
                            **(self.brief("cr", c.place) if free else self.brief(None, None)),
                            **followed((p.entry, p.delta) for p in now.posts(now.all, lambda x: x == c))})
        return out

    def equity(self):
        now, out = self.now, []
        parts = ("brought-in", "contributed", "distributed", "result", "unidentified")
        part = lambda c: "result" if earning(c) else {"opening": "brought-in"}.get(of(c).line, of(c).line)
        inside = lambda c: earning(c) or of(c).element == "equity"
        opening = now.posts(now.before, inside)
        issued = [p for p in opening if not self.meets or p.entry in self.then.all]
        closing = lambda look, when: -sum(v for c, v in when.items() if inside(c))
        flow = lambda look, name: -sum(look.turn(c) for c in self.book.cells if inside(c) and part(c) == name)
        rows = [("opening", issued, lambda look: closing(look, look.first)), ("corrections", [p for p in opening if p not in issued], None)]
        rows += [(name, [p for p in now.posts(now.during, inside) if part(p.cell) == name], lambda look, name=name: flow(look, name)) for name in parts]
        rows += [("closing", now.posts(now.all, inside), lambda look: closing(look, look.last))]
        for name, posts, measure in rows:
            amount = None if name == "corrections" and not self.meets else str(-sum(p.delta for p in posts))
            out.append({"line": name, "amount": amount, "prior": self.prior(measure) if measure else None, **measured(posts, -1)})
        return out

    def spots(self):
        out = {}
        for c in self.book.cells:
            if of(c).line == "cash" or of(c).element == "held":
                out.setdefault((c.unit, c.place), []).append(c)
        return out

    def told(self, e):
        out = collections.Counter()
        for m in e.moves:
            if m.b.account.startswith("memo:counted"):
                out[(m.b.unit, m.b.place)] += m.amount
        if not out and e.kind == "count":
            out[("item:" + e.at["item"] if e.at["item"] else "cr", e.at["place"])] = 0
        return out

    def last_count(self, unit, place):
        now, last, late = self.now, None, None
        cells = self.spots().get((unit, place), [])
        for e in self.book.entries:
            seen = self.told(e)
            if (unit, place) not in seen or not cells:
                continue
            if e in now.all:
                upto = now.all[:now.all.index(e) + 1]
                after = sum(d for x in upto for m in x.moves for c, d in ends(m) if c in cells)
                own = sum(d for m in e.moves for c, d in ends(m) if c in cells)
                last = (e, seen[(unit, place)], after - own, after)
            elif e.time is not None and e.time <= now.end:
                late = e
        return last, late

    def state(self, last, late):
        if last is None:
            return "late" if late else "missing"
        e, seen, before, after = last
        if seen != after:
            return "open"
        if e in self.now.before:
            return "late" if late else "old"
        return "agrees" if seen == before else "differs"

    def brief(self, unit, place):
        last = self.last_count(unit, place)[0] if unit else None
        if last is None:
            return {"counted": None, "countedMs": None, "difference": None}
        return {"counted": str(last[1]), "countedMs": big(last[0].time), "difference": str(last[1] - last[2])}

    def counts(self):
        out = []
        for (unit, place), cells in sorted(self.spots().items()):
            last, late = self.last_count(unit, place)
            books = sum(self.now.last[c] for c in cells)
            if not books and not last and not late:
                continue
            shown = last[0] if last else late
            out.append({"unit": unit, "place": word(place), "books": str(books), **self.brief(unit, place),
                        "unbooked": str(last[1] - last[3]) if last else None, "since": str(books - last[3]) if last else None,
                        "state": self.state(last, late), "entries": [shown.id] if shown else []})
        return out

    def usage(self, item, place):
        uses = {}
        for u in self.p.get("uses", []):
            uses.setdefault((u["item"], u.get("place") or ""), u["designation"])
        return uses.get((item, place)) or uses.get((item, ""))

    def piles(self):
        out = {}
        for c in self.book.cells:
            k = of(c)
            if c.unit.startswith("item:") and k.element in ("held", "in", "out") or k.code == "memo:unpriced" and c.unit.startswith("item:"):
                out.setdefault((c.unit[5:], c.place), []).append(c)
            elif k.line == "stock" or k.code in ("revenue:goods", "expense:goods"):
                out.setdefault((c.item, c.place), []).append(c)
        return dict(sorted(out.items()))

    def registered(self):
        return any(c.account.startswith("memo:unpriced") for c in self.book.cells)

    def figures(self, look, cells):
        total = lambda table, pick: sum(table[c] for c in cells if pick(of(c)))
        turn = lambda code: sum(look.turn(c) for c in cells if of(c).code == code)
        out = {"closing": total(look.last, lambda k: k.element == "held"), "cost": total(look.last, lambda k: k.line == "stock"), "sold": turn("out:sold"),
               "earned": -turn("revenue:goods"), "released": turn("expense:goods"), "unpriced": total(look.last, lambda k: k.code == "memo:unpriced")}
        if not self.registered() and out["cost"] == 0 and out["closing"] > 0:
            out["unpriced"] = out["closing"]
        return out

    def resources(self):
        now, out = self.now, []
        for (item, place), cells in self.piles().items():
            total = lambda table, pick: sum(table[c] for c in cells if pick(of(c)))
            held, cost = (lambda k: k.element == "held"), (lambda k: k.line == "stock")
            ways = {side: {k.code.split(":")[1]: str(natural(side, sum(now.turn(c) for c in cells if of(c) == k))) for k in CHART if k.element == side} for side in ("in", "out")}
            opening, closing = total(now.first, held), total(now.last, held)
            moved = closing - opening - sum(map(int, ways["in"].values())) + sum(map(int, ways["out"].values()))
            is_stock = lambda c: of(c).line == "stock"
            added = sum(m.amount for e in now.during for m in e.moves if m.b in cells and is_stock(m.b) and not is_stock(m.a))
            released = sum(m.amount for e in now.during for m in e.moves if m.a in cells and is_stock(m.a) and not is_stock(m.b))
            value = {"opening": total(now.first, cost), "added": added, "released": released, "closing": total(now.last, cost)}
            value["moved"] = value["closing"] - value["opening"] - added + released
            f = self.figures(now, cells)
            show = lambda table: {k: str(v) for k, v in table.items()}
            prior = {"then": show(self.figures(self.then, cells)), "now": show(self.figures(self.again, cells))} if self.then else None
            idle = not any((opening, closing, moved, *map(int, ways["in"].values()), *map(int, ways["out"].values()), *value.values(), f["sold"], f["earned"], f["released"]))
            if idle and (prior is None or not any(int(v) for side in prior.values() for v in side.values())):
                continue
            physical = [c for c in cells if held(of(c))]
            out.append({"item": word(item), "place": word(place), "use": self.usage(item, place), "opening": str(opening), "in": ways["in"], "out": ways["out"],
                        "moved": str(moved), "closing": str(closing),
                        "states": {k.code.split(":")[1]: str(sum(now.last[c] for c in cells if of(c) == k)) for k in CHART if k.element == "held"},
                        **(self.brief("item:" + item, place) if physical else self.brief(None, None)), "cost": str(value["closing"]), "value": show(value),
                        "earned": str(f["earned"]), "released": str(f["released"]), "unpriced": str(f["unpriced"]), "prior": prior,
                        **measured(now.posts(now.all, lambda c: c in physical))})
        return out

    def custody(self):
        now, out = self.now, []
        for c in self.book.cells:
            if of(c).code == "held:custody" and (now.first[c] or now.debit[c] or now.credit[c]):
                out.append({"item": c.unit[5:], "place": word(c.place), "lot": word(c.lot), "party": word(c.party), "opening": str(now.first[c]),
                            "received": str(now.debit[c]), "returned": str(now.credit[c]), "closing": str(now.last[c]),
                            **followed((p.entry, p.delta) for p in now.posts(now.all, lambda x: x == c))})
        return out

    def quotes(self, side):
        last = {}
        for q in self.p.get("quotes", []):
            key = (q["item"], q["place"])
            if q["side"] == side and int(q["atMs"]) <= self.now.end and (key not in last or int(last[key]["atMs"]) <= int(q["atMs"])):
                last[key] = q
        return last

    def worths(self):
        items = {}
        for (item, place), cells in self.piles().items():
            f = self.figures(self.now, cells)
            if not item or not f["closing"] and not f["cost"]:
                continue
            w = items.setdefault(item, collections.Counter())
            w["units"] += f["closing"]
            w["cost"] += f["cost"]
            w["free"] += sum(self.now.last[c] for c in cells if of(c).code == "held:free")
            if self.usage(item, place) == "sale":
                w["sale"] += f["closing"]
                w["sale_cost"] += f["cost"]
        for item, w in items.items():
            bids = sorted((q for (i, _), q in self.quotes("bid").items() if i == item), key=lambda q: (-int(q["price"]), q["place"]))
            w["bids"], w["asks"] = bids, [q for (i, _), q in sorted(self.quotes("ask").items()) if i == item]
            w["used"] = []
            free, sale = max(w["free"], 0), max(w["sale"], 0)
            for q in bids:
                depth = int(q["depth"] or 0) if q.get("depth") else 0
                take, sell = min(depth, free), min(depth, sale)
                free, sale = free - take, sale - sell
                w["used"].append(take)
                w["reachable"] += take
                w["proceeds"] += take * int(q["price"])
                w["matched"] += sell
                w["matched_proceeds"] += sell * int(q["price"])
            w["impairment"] = None
            if w["matched"] > 0 and w["sale_cost"] >= 0:
                w["impairment"] = max(0, (2 * w["matched"] * w["sale_cost"] + w["sale"]) // (2 * w["sale"]) - w["matched_proceeds"])
        return items

    def values(self):
        age = lambda q: {"atMs": q["atMs"], "ageMs": str(self.now.end - int(q["atMs"]))}
        out = []
        for item, w in sorted(self.worths().items()):
            if w["bids"] or w["asks"]:
                out.append({"item": item, "units": str(w["units"]), "free": str(w["free"]), "cost": str(w["cost"]), "reachable": str(w["reachable"]),
                            "proceeds": str(w["proceeds"]), "unmatched": str(w["free"] - w["reachable"]), "forSale": str(w["sale"]), "forSaleCost": str(w["sale_cost"]),
                            "impairment": big(w["impairment"]),
                            "bids": [{"place": q["place"], "price": q["price"], "depth": q.get("depth"), "used": str(u), **age(q)} for q, u in zip(w["bids"], w["used"])],
                            "asks": [{"place": q["place"], "price": q["price"], "depth": q.get("depth"), **age(q)} for q in w["asks"]]})
        return out

    def tree(self, axis):
        listed = [(x["id"], x.get("parent")) for x in self.p.get({"purpose": "purposes", "place": "places", "party": "parties"}[axis], [])]
        parents = dict(listed)
        for _, up in listed:
            if up:
                parents.setdefault(up, None)
        for name in sorted({getattr(c, axis) for c in self.book.cells} - {""}):
            parents.setdefault(name, None)
        return [i for i, _ in listed], parents

    def up(self, axis, name):
        parents, out = self.tree(axis)[1], []
        while name:
            out.append(name)
            name = parents[name]
        return out or [None]

    def cut(self, axis):
        now, out = self.now, []
        listed, parents = self.tree(axis)
        rows = {x["id"]: x for x in self.p.get({"purpose": "purposes", "place": "places", "party": "parties"}[axis], [])}
        for name in [*parents, None]:
            under = [c for c in self.book.cells if name in self.up(axis, getattr(c, axis))]
            own = [c for c in under if (getattr(c, axis) or None) == name]
            net = lambda look, cells: -sum(look.turn(c) for c in cells if earning(c))
            side = lambda element: natural(element, sum(now.turn(c) for c in under if of(c).element == element))
            assets = lambda cells: sum(now.last[c] for c in cells if of(c).element == "asset")
            ours = sum(now.last[c] for c in under if of(c).code in OURS)
            theirs = -sum(now.last[c] for c in under if of(c).element == "liability")
            tied = sum(now.last[c] for c in under if of(c).line == "restricted")
            live = any(now.debit[c] or now.credit[c] for c in under if earning(c)) or self.then and (net(self.then, under) or net(self.again, under))
            live = live or {"purpose": False, "place": assets(under) != 0, "party": bool(ours or theirs or tied)}[axis]
            if name not in listed and not live:
                continue
            row, known = {"id": name}, rows.get(name)
            if axis != "party":
                row["parent"] = parents.get(name)
            if axis == "purpose":
                row.update({k: known[k] if known else None for k in ("title", "level", "aim")})
            else:
                row["kind"] = known["kind"] if known else None
            row["listed"] = known is not None
            sums = collections.Counter()
            for c in under:
                if earning(c):
                    sums[head(of(c))] -= now.turn(c)
            row["lines"] = [{"line": CHART[at].line, "amount": str(v)} for at, v in sorted(sums.items()) if v]
            row.update(revenue=str(side("revenue")), cost=str(side("expense")), net=str(net(now, under)), direct=str(net(now, own)))
            if axis == "place":
                row.update(holds=str(assets(under)), directHolds=str(assets(own)))
            if axis == "party":
                row.update(owedToUs=str(ours), owedByUs=str(theirs), tied=str(tied))
            row["prior"] = self.prior(lambda look: net(look, under))
            row.update(followed((p.entry, p.delta) for p in now.posts(now.during, lambda c: earning(c) and c in under)))
            out.append(row)
        return out

    def goals(self):
        out = {}
        for p in self.p.get("purposes", []):
            for g in p["goals"]:
                out[(p["id"], g["metric"])] = int(g["amount"])
        return out

    def outcomes(self):
        now, out = self.now, []
        listed, parents = self.tree("purpose")
        level = {p["id"]: p["level"] for p in self.p.get("purposes", [])}
        goals = self.goals()
        results = [c for c in self.book.cells if of(c).code in ("outcome:achieved", "outcome:claimed")]
        keys = set(goals) | {(name, c.unit[7:]) for c in results for name in self.up("purpose", c.purpose)}
        place = [*parents, None]
        for name, metric in sorted(keys, key=lambda k: (place.index(k[0]), k[1])):
            under = [c for c in results if c.unit[7:] == metric and name in self.up("purpose", c.purpose)]
            done, said = ([c for c in under if of(c).code == code] for code in ("outcome:achieved", "outcome:claimed"))
            standing = level.get(name, "standing") == "standing"
            turn = lambda look, cells: sum(look.turn(c) for c in cells)
            last = lambda cells: sum(now.last[c] for c in cells)
            seen = any(now.debit[c] or now.credit[c] for c in done)
            ever = seen or any(now.first[c] for c in done)
            goal, recorded = goals.get((name, metric)), seen if standing else ever
            measure = turn(now, done) if standing else last(done)
            costs = [c for c in self.book.cells if of(c).element == "expense" and name in self.up("purpose", c.purpose)]
            state = "no-goal" if goal is None else "unknown" if not recorded else "reached" if measure >= goal else "short"
            own = [c for c in done if (c.purpose or None) == name]
            row = {"purpose": name, "metric": metric, "goal": big(goal), "span": "period" if standing else "start",
                   "achieved": str(turn(now, done)) if seen else None, "direct": str(turn(now, own)) if seen else None, "claimed": str(turn(now, said)),
                   "toDate": str(last(done)) if ever else None, "claimedToDate": str(last(said)),
                   "missing": str(max(goal - measure, 0)) if goal is not None and recorded else None, "state": state,
                   "cost": str(turn(now, costs)), "costToDate": str(last(costs)), "prior": self.prior(lambda look: turn(look, done))}
            row.update(followed((p.entry, p.delta) for p in now.posts(now.during if standing else now.all, lambda c: c in done)))
            out.append((row, measure, turn(now, said) if standing else last(said), recorded, standing, goal))
        return out

    def instruments(self):
        now, out = self.now, []
        books = [c for c in self.book.cells if c.account.startswith("holder:")]
        for unit, lot in sorted({(c.unit, c.lot) for c in books}):
            held, issue = ([c for c in books if (c.unit, c.lot) == (unit, lot) and of(c).code == code] for code in ("holder:register", "holder:outstanding"))
            sums = collections.Counter()
            for e in now.during:
                for m in e.moves:
                    a, b = m.a in held, m.b in held
                    if a and b:
                        sums["transferred"] += m.amount
                    elif b:
                        sums["issued" if m.a in issue else "other"] += m.amount
                    elif a and m.b in issue:
                        sums["retired"] += m.amount
                    elif a:
                        sums["other"] -= m.amount
            touched = sorted({e.id: e for e in now.all for m in e.moves if m.a in held or m.b in held}.values(), key=Entry.key)
            live = [c for c in held if now.first[c] or now.debit[c] or now.credit[c]]
            out.append({"unit": unit, "lot": word(lot), "opening": str(sum(now.first[c] for c in held)), **{k: str(sums[k]) for k in ("issued", "retired", "transferred", "other")},
                        "closing": str(sum(now.last[c] for c in held)), "outstanding": str(-sum(now.last[c] for c in issue)),
                        "holders": str(sum(1 for c in live if now.last[c])), "count": str(len(touched)), "entries": [e.id for e in touched],
                        "detail": [{"party": word(c.party), "opening": str(now.first[c]), "in": str(now.debit[c]), "out": str(now.credit[c]), "closing": str(now.last[c]),
                                    **followed((p.entry, p.delta) for p in now.posts(now.all, lambda x: x == c))} for c in live]})
        return out

    def contracts(self):
        now, out = self.now, []
        for c in self.book.cells:
            k = of(c)
            kind = ("owed-to-us" if k.code in OURS else "allowance" if k.code == "asset:allowance" else "tied-up" if k.code in TIED else "promised" if k.code == "memo:committed"
                    else "held-for-others" if k.code == "held:custody" else "owed-by-us" if k.element == "liability" else None)
            closing = now.last[c]
            if not kind or not closing:
                continue
            wrong = closing > 0 if k.element == "liability" or kind == "allowance" else closing < 0
            if wrong:
                kind = {"owed-to-us": "owed-by-us", "owed-by-us": "owed-to-us"}.get(kind, kind)
            sums, order = collections.Counter(), {}
            for p in now.posts(now.all, lambda x: x == c):
                sums[p.entry.id] += p.delta if closing > 0 else -p.delta
                order[p.entry.id] = p.entry
            rest, pieces = abs(closing), []
            for e in sorted(order.values(), key=Entry.key, reverse=True):
                if rest and sums[e.id] > 0:
                    pieces.append((e, min(rest, sums[e.id])))
                    rest -= pieces[-1][1]
            out.append((kind, c, abs(closing), wrong, pieces[::-1]))
        return sorted(out, key=lambda o: (o[0], of(o[1]).at, o[1].unit, sort_key(o[1])))

    def open(self):
        return [{"kind": kind, "line": of(c).line, "account": c.account, "unit": c.unit, **dims(c), "amount": str(amount), "wrongSide": wrong,
                 "sinceMs": str(pieces[0][0].time), "ageMs": str(self.now.end - pieces[0][0].time), "count": str(len(pieces)), "entries": [e.id for e, _ in pieces]}
                for kind, c, amount, wrong, pieces in self.contracts()]

    def ageing(self):
        sums = {}
        for kind, c, amount, wrong, pieces in self.contracts():
            row = sums.setdefault((kind, of(c).at, c.unit), [0, collections.Counter()])
            row[0] += 1
            for e, part in pieces:
                row[1][next(name for name, limit in AGES if limit is None or self.now.end - e.time < limit)] += part
        return [{"kind": kind, "line": CHART[at].line, "unit": unit, "amount": str(sum(ages.values())), "contracts": str(n), "ages": {name: str(ages[name]) for name, _ in AGES}}
                for (kind, at, unit), (n, ages) in sorted(sums.items())]

    def trial(self):
        now, out = self.now, []
        for at, account, unit in sorted({(of(c).at, c.account, c.unit) for c in self.book.cells}):
            mine = [c for c in self.book.cells if (c.account, c.unit) == (account, unit)]
            first, debit, credit = (sum(t[c] for c in mine) for t in (now.first, now.debit, now.credit))
            if first or debit or credit:
                ids = [e.id for e in now.during if any(c in mine for m in e.moves for c in (m.a, m.b))]
                out.append({"account": account, "unit": unit, "element": CHART[at].element, "line": CHART[at].line, "opening": str(first), "debits": str(debit),
                            "credits": str(credit), "closing": str(first + debit - credit), "count": str(len(ids)), "entries": ids})
        return out

    def public(self):
        subjects = [{"id": f"faction:{self.book.entity}"}] if not self.p.get("public") else self.p["public"]["subjects"]
        names = {n for e in self.book.entries for n in [*e.at.values(), *(x for m in e.moves for c in (m.a, m.b) for x in c)]}
        out = []
        paid = ("asset:stock", "asset:wip", "asset:plant", "expense")
        starts = lambda cell, codes: any(of(cell).code == code or of(cell).code.startswith(code + ":") for code in codes)
        table = {"credits_earned": ("cr", ("revenue:goods", "revenue:service"), ()), "credits_spent": ("cr", ("asset:cash", "asset:restricted"), paid),
                 "exchange_credits_earned": ("cr", ("revenue:goods",), ()), "items_crafted": ("item", ("in:made",), ()), "ore_mined": ("item", ("in:mined",), ()),
                 "ships_lost": ("lot", ("asset:plant",), ("expense:loss",)), "trades_completed": ("entry", ("in:bought",), ("out:sold",))}
        for metric, (unit, source, target) in table.items():
            for s in subjects:
                known = all(s.get(k) in names for k in ("actor", "place") if s.get(k))
                total, touched, lots = 0, [], collections.Counter()
                for e in self.now.during:
                    change, trades = 0, 0
                    for m in e.moves:
                        if metric == "trades_completed":
                            sign = 1 if starts(m.a, source) or starts(m.b, target) else -1 if starts(m.b, source) or starts(m.a, target) else 0
                        else:
                            fits = lambda a, b: starts(a, source) and (not target or starts(b, target))
                            sign = 1 if fits(m.a, m.b) else -1 if fits(m.b, m.a) else 0
                        for k in ("actor", "place"):
                            here = {getattr(m.a, k), getattr(m.b, k)} - {""} or {e.at[k]}
                            if s.get(k) and s[k] not in here:
                                sign = 0
                        if not sign or not known:
                            continue
                        if metric == "trades_completed":
                            trades = sign
                        elif metric == "ships_lost":
                            lot = m.a.lot or m.b.lot
                            if lot.startswith("ship:"):
                                was = lots[lot] > 0
                                lots[lot] += sign * m.amount
                                change += (lots[lot] > 0) - was
                        else:
                            change += sign * m.amount
                    total += change + trades
                    if change + trades:
                        touched.append(e.id)
                out.append({"metric": metric, "subject": s["id"], "unit": unit, "fromMs": self.p["period"]["fromMs"], "toMs": self.p["period"]["toMs"],
                            "amount": str(total) if known else None, "count": str(len(touched)), "entries": touched})
        return out

    def rules(self, journal, policy):
        digest = lambda text: "sha256:" + hashlib.sha256(text.encode()).hexdigest()
        return {"standard": "0.3", "policy": digest(policy), "journal": digest(journal), "entries": str(len(self.book.entries)), "repeats": str(self.book.repeats),
                "refs": "all", "rows": "all", "pools": self.p.get("pools", "place"), "materiality": self.p.get("materiality", "0")}
