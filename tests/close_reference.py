"""A second close in plain Python, written from docs/statement.md, to compare with gaiap close."""

import collections
import itertools
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("place", "item", "lot", "purpose", "actor", "party")
DAY = 86_400_000
MONEY, EARNED, CREDIT = ("asset", "liability", "equity", "revenue", "expense"), ("revenue", "expense"), ("liability", "equity", "revenue", "in")
ACTIVITIES = {"Operating": "operating", "Investing": "investing", "Financing": "financing", "Unidentified": "unidentified", "Internal": "brought-in"}
FLOWS = list(ACTIVITIES.values())
GROUPS = ("revenue", "support", "cost-of-sales", "operating-cost", "impairment", "loss", "recovery", "windfall", "finance", "tax")
GROUP = {"support": "support", "grants": "support", "cost-of-sales": "cost-of-sales", "impairment": "impairment", "casualties": "loss", "shrinkage": "loss",
         "recoveries": "recovery", "disposal-gains": "windfall", "finance-income": "finance", "finance-cost": "finance", "tax": "tax"}
NET = {"opening": "brought-in", "contributed": "contributed", "distributed": "distributed", "unidentified": "unidentified"}
AGES = {"day": 1, "three-days": 3, "week": 7, "month": 30, "older": float("inf")}
ACTS = ("working", "travelling", "waiting", "idle", "offline")
WAITS = ("owed-to-us", "owed-by-us", "claimed", "promised-to-pay", "promised-to-deliver")
UNEXPLAINED = ("equity:unidentified", "in:found", "out:missing")
SECTIONS = ("trust position performance result cash liquidity equity resources custody jobs hours outcomes purposes places parties members "
            "instruments outsiders funds open ageing counts questions notes trial").split()
Class = collections.namedtuple("Class", "code element line activity takes repeats head")
Cell = collections.namedtuple("Cell", ("at", "unit", "account", *NAMES))
Move = collections.namedtuple("Move", "entry amount source target basis clears")
Flow = collections.namedtuple("Flow", "entry other amount inward")
Gap = collections.namedtuple("Gap", "entry found goods item place lot units booked worth")
Node = collections.namedtuple("Node", "name row parent")


def read_chart():
    heads, out = {}, []
    lines = re.findall(r'^    (row|once)\("([^"]+)", (.*)\),$', (ROOT / "crates/ledger/src/chart.rt").read_text(), re.M)
    for at, (form, code, rest) in enumerate(lines):
        element, line, activity, *takes = (part.strip().strip('"') for part in rest.split(","))
        head = heads.setdefault((element, line), at)
        out.append(Class(code, element.lower(), line, ACTIVITIES[activity], takes[0] if takes else "pilqaw", form == "row", head))
    return out


CHART = read_chart()
AT = {row.code: at for at, row in enumerate(CHART)}


def kind(cell):
    return CHART[cell.at]


def side(cell):
    return -1 if kind(cell).element in CREDIT else 1


def own(cell):
    return kind(cell).line in ("cash", "restricted")


def earned(cell):
    return kind(cell).element in EARNED


def carries(cell):
    return kind(cell).line in ("stock", "plant")


def shelved(cell):
    return kind(cell).element == "held" and cell.unit.startswith("item:")


def good(unit):
    return unit.partition(":")[2]


def group(row):
    return GROUP.get(row.line, "revenue" if row.element == "revenue" else "operating-cost")


def owing(cell):
    row, pledged = kind(cell), re.match(r"\w+:\w+:pledge", cell.account)
    names = {"asset:receivable": "owed-to-us", "asset:advance": "owed-to-us", "asset:lent": "owed-to-us", "memo:committed": "promised-to-pay",
             "memo:promised": "promised-to-deliver", "memo:claimed": "pledged-to-us" if pledged else "claimed", "memo:exposed": "pledged-by-us" if pledged else "at-risk"}
    return names.get(row.code, "owed-by-us" if row.element == "liability" else None)


def named(cell):
    return {name: getattr(cell, name) for name in NAMES if getattr(cell, name)}


def given(**names):
    return {key: value for key, value in names.items() if value}


def nonzero(sums):
    return {name: amount for name, amount in sums.items() if amount}


def ends(moves):
    return (end for m in moves for end in ((m.source, -m.amount), (m.target, m.amount)))


def posts(entries):
    return ((entry, cell, delta) for entry in entries for cell, delta in ends(entry.moves))


def balance(entries):
    sums = collections.Counter()
    for _, cell, delta in posts(entries):
        sums[cell] += delta
    return sums


def shared(total, weights):
    whole, upto, before, parts = sum(weights), 0, 0, []
    for weight in weights:
        upto += weight
        reached = (2 * abs(total) * upto + whole) // (2 * whole) if whole else 0
        parts.append((reached - before) * (1 if total >= 0 else -1))
        before = reached
    return parts


def rest(rows, keys):
    return [{"merged": len(rows), **{key: sum(row.get(key, 0) for row in rows) for key in keys if any(key in row for row in rows)}}] if rows else []


def plain(value):
    if isinstance(value, dict):
        return {key: plain(part) for key, part in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(part) for part in value]
    return str(value) if isinstance(value, int) and not isinstance(value, bool) else value


class Entry:
    def __init__(self, row):
        self.id, self.at = row["id"], {name: row["at"].get(name) or "" for name in NAMES}
        self.effective, self.observed, self.admitted = (None if row[key] is None else int(row[key]) for key in ("effectiveMs", "observedMs", "admittedMs"))
        self.moves = [Move(self, int(m["amount"]), self.cell(m["unit"], m["from"]), self.cell(m["unit"], m["to"]), m["basis"], m.get("clears")) for m in row["moves"]]

    def cell(self, unit, end):
        at = AT[":".join(end["account"].split(":")[:2])]
        names = ((end[name] if name in end else self.at[name]) or "" for name in NAMES)
        return Cell(at, unit, end["account"], *(name if mark in CHART[at].takes else "" for mark, name in zip("pilqaw", names)))

    def order(self):
        first = lambda *times: next((time for time in times if time is not None), float("inf"))
        return first(self.effective, self.observed, self.admitted), first(self.admitted, self.observed, self.effective), self.id


class View:
    def __init__(self, entries, period):
        self.start, self.end, self.known = (int(period[key]) for key in ("fromMs", "toMs", "knownByMs"))
        dated = [entry for entry in entries if None not in (entry.effective, entry.admitted)]
        self.seen = [entry for entry in dated if entry.effective <= self.end and entry.admitted <= self.known]
        self.now = [entry for entry in self.seen if entry.effective > self.start]
        self.closing, self.turnover = balance(self.seen), balance(self.now)
        self.opening = collections.Counter({cell: self.closing[cell] - self.turnover[cell] for cell in self.closing})


class Tree:
    def __init__(self, name, rows, used):
        self.name, listed = name, {row["id"]: row for row in rows}
        self.nodes, names = {}, [row["id"] for row in rows if not row.get("parent")]
        names += sorted((used | {row["parent"] for row in rows if row.get("parent")}) - set(listed) - {""}) + [""]
        for top in names:
            self.grow(Node(top, listed.get(top), None), rows)

    def grow(self, node, rows):
        self.nodes[node.name] = node
        for row in rows:
            if node.name and row.get("parent") == node.name:
                self.grow(Node(row["id"], row, node.name), rows)

    def up(self, name):
        while name is not None:
            yield name
            name = self.nodes[name].parent

    def under(self, name):
        return {other for other in self.nodes if name in self.up(other)}


class Statement:
    def __init__(self, rows, policy, refs=None):
        self.entries, self.policy, self.refs = sorted(map(Entry, {row["id"]: row for row in rows}.values()), key=Entry.order), policy, refs
        self.rank = {entry: rank for rank, entry in enumerate(self.entries)}
        self.moves = {f"{entry.id}:{at}": m for entry in self.entries for at, m in enumerate(entry.moves)}
        self.cells = sorted({cell for _, cell, _ in posts(self.entries)})
        self.kinds = {party["id"]: party["kind"] for party in policy.get("parties", [])}
        told = {key: int(value) for key, value in (policy.get("limits") or {}).items() if key != "reason" and value is not None}
        self.limits = {"freshMs": DAY, "idleMs": 7 * DAY, "unexplained": 100, **told}
        self.now, prior = View(self.entries, policy["period"]), policy.get("prior")
        self.past = [View(self.entries, {**prior, "knownByMs": known}) for known in (prior["knownByMs"], self.now.known)] if prior else None
        self.adjoins = bool(prior) and self.past[0].end == self.now.start
        self.cost, self.gaps = self.share_costs(), self.find_gaps()
        self.spots, self.running, self.flown = self.find_counts(), self.find_jobs(), self.find_hours()
        self.trees = {name: Tree(name, policy.get(rows, []), {getattr(cell, name) for cell in self.cells})
                      for name, rows in (("purpose", "purposes"), ("place", "places"), ("party", "parties"))}

    def page(self):
        return {name: plain(getattr(self, name)()) for name in SECTIONS}

    def trail(self, parts):
        sums = collections.Counter()
        for entry, amount in parts:
            sums[self.rank[entry]] += amount
        largest = sorted((rank for rank in sums if sums[rank]), key=lambda rank: (-abs(sums[rank]), rank))
        return {"count": len(largest), "entries": [self.entries[rank].id for rank in sorted(largest[:self.refs])]}

    def of(self, entries, cells):
        return self.trail((entry, delta) for entry, cell, delta in posts(entries) if cell in cells)

    def prior(self, figure):
        return dict(zip(("then", "now"), map(figure, self.past))) if self.past else None

    def related(self, cell):
        return self.kinds.get(cell.party) in ("self", "member", "related")

    def grouped(self, key):
        groups = collections.defaultdict(list)
        for cell in self.cells:
            if key(cell) is not None:
                groups[key(cell)].append(cell)
        return sorted(groups.items())

    def position(self):
        rows, result = [], len(CHART)
        for head, cells in self.grouped(lambda cell: result if earned(cell) else kind(cell).head if kind(cell).element in MONEY else None):
            sign, inside, turns = side(cells[0]) if head < result else -1, set(cells), collections.Counter()
            for m in (m for entry in self.now.now for m in entry.moves if (m.source in inside) != (m.target in inside)):
                cell, delta = (m.source, -m.amount) if m.source in inside else (m.target, m.amount)
                turns[cell, delta * sign > 0] += m.amount

            def turn(cells):
                opening, closing = (sign * sum(balances[cell] for cell in cells) for balances in (self.now.opening, self.now.closing))
                into, out = (sum(turns[cell, up] for cell in cells) for up in (True, False))
                moved = closing - opening - into + out
                return {"opening": opening, "in": into, "out": out, **({"moved": moved} if moved else {}), "closing": closing}

            line, prior = turn(cells), self.prior(lambda view: sign * sum(view.closing[cell] for cell in cells))
            if not any((*line.values(), *(prior or {}).values())):
                continue
            detail = []
            for _, part in itertools.groupby(cells, key=lambda cell: cell.account if head == result else cell):
                part = list(part)
                if any(turn(part).values()):
                    detail.append({"account": part[0].account, **(named(part[0]) if head < result else {}), **turn(part), **self.of(self.now.seen, set(part))})
            light = [row for row in detail if not row["opening"] and not row["closing"]]
            name, element = (kind(cells[0]).line, kind(cells[0]).element) if head < result else ("result", "equity")
            gross = {"gross": {way: sum(gap.booked or 0 for gap in self.gaps if gap.found == (way == "in")) for way in ("in", "out")}}
            rows.append({"line": name, "element": element, **line, "related": sign * sum(self.now.closing[cell] for cell in cells if self.related(cell)), "prior": prior,
                         **(gross if name == "unidentified" else {}), **self.of(self.now.seen, inside),
                         "detail": [row for row in detail if row not in light] + rest(light, ("opening", "in", "out", "moved", "closing"))})
        return rows

    def performance(self):
        rows = []
        for head, cells in self.grouped(lambda cell: kind(cell).head if earned(cell) else None):
            row, sign = CHART[head], side(cells[0])
            amount = lambda view: sign * sum(view.turnover[cell] for cell in cells)
            touched = any((m.source in cells) != (m.target in cells) for entry in self.now.now for m in entry.moves)
            prior = self.prior(amount)
            if not touched and not any((prior or {}).values()):
                continue
            detail = [{"account": cell.account, **named(cell), "amount": sign * self.now.turnover[cell], **self.of(self.now.now, {cell})} for cell in cells if self.now.turnover[cell]]
            rows.append({"line": row.line, "element": row.element, "group": group(row), "repeats": row.repeats, "amount": amount(self.now),
                         "related": sign * sum(self.now.turnover[cell] for cell in cells if self.related(cell)), "prior": prior, **self.of(self.now.now, set(cells)), "detail": detail})
        return rows

    def gained(self, view, keep=lambda row: True):
        return -sum(amount for cell, amount in view.turnover.items() if earned(cell) and keep(kind(cell)))

    def result(self):
        brief = lambda view: {"net": self.gained(view), "repeatable": self.gained(view, lambda row: row.repeats), "once": self.gained(view, lambda row: not row.repeats)}
        groups = [{"group": name, "amount": self.gained(self.now, lambda row: group(row) == name)} for name in GROUPS]
        return {**brief(self.now), "groups": groups, "prior": self.prior(brief)}

    def flows(self, view):
        for m in (m for entry in view.now for m in entry.moves):
            ours, gap = (own(m.source), own(m.target)), self.moves[m.clears] if m.clears else None
            if all(ours):
                continue
            if gap and gap.entry in view.now and own(gap.source) != own(gap.target):
                inward = own(gap.target)
                yield Flow(m.entry, gap.source if inward else gap.target, -m.amount, inward)
                if not any(ours):
                    yield Flow(m.entry, m.source if inward else m.target, m.amount, inward)
            elif any(ours):
                yield Flow(m.entry, m.target if ours[0] else m.source, m.amount, ours[1])

    def cash(self):
        key, signed = lambda flow: (FLOWS.index(kind(flow.other).activity), kind(flow.other).head), lambda flow: flow.amount if flow.inward else -flow.amount
        turn = lambda flows: {"in": sum(flow.amount for flow in flows if flow.inward), "out": sum(flow.amount for flow in flows if not flow.inward)}
        shown = lambda flows: {**turn(flows), "amount": sum(map(signed, flows)), **self.trail((flow.entry, signed(flow)) for flow in flows)}
        rows, flows = [], list(self.flows(self.now))
        for want in sorted({key(flow) for view in (self.now, *(self.past or [])) for flow in self.flows(view)}):
            mine, prior = [flow for flow in flows if key(flow) == want], self.prior(lambda view: sum(signed(flow) for flow in self.flows(view) if key(flow) == want))
            if not any((*turn(mine).values(), *(prior or {}).values())):
                continue
            parts = [(cell, [flow for flow in mine if flow.other == cell]) for cell in sorted({flow.other for flow in mine})]
            rows.append({"activity": FLOWS[want[0]], "line": CHART[want[1]].line, "element": CHART[want[1]].element, **shown(mine), "prior": prior,
                         "detail": [{"account": cell.account, **named(cell), **shown(part)} for cell, part in parts if any(turn(part).values())]})
        return rows

    def credits(self, view):
        held = lambda balances, line: sum(amount for cell, amount in balances.items() if kind(cell).line == line)
        moved = {name: sum(flow.amount if flow.inward else -flow.amount for flow in self.flows(view) if kind(flow.other).activity == name) for name in FLOWS}
        free, restricted = held(view.closing, "cash"), held(view.closing, "restricted")
        return {"opening": held(view.opening, "cash") + held(view.opening, "restricted"), **moved, "closing": free + restricted, "free": free, "restricted": restricted}

    def liquidity(self):
        moments = [self.now.start, *sorted({entry.effective for entry in self.now.now})]
        upto = lambda time: sum(delta for entry, cell, delta in posts(self.now.seen) if entry.effective <= time and kind(cell).line == "cash")
        amount, time = min((upto(time), time) for time in moments)
        return {**self.credits(self.now), "lowest": {"amount": amount, "atMs": time}, "prior": self.prior(self.credits)}

    def slot(self, cell):
        return "result" if earned(cell) else NET[kind(cell).line] if kind(cell).element == "equity" else None

    def net(self, view):
        total = lambda balances, keep: -sum(amount for cell, amount in balances.items() if keep(self.slot(cell)))
        moved = {name: total(view.turnover, lambda slot: slot == name) for name in ("brought-in", "contributed", "distributed", "result", "unidentified")}
        return {"opening": total(view.opening, bool), **moved, "closing": total(view.closing, bool)}

    def equity(self):
        claims, amounts = {cell for cell in self.cells if self.slot(cell)}, self.net(self.now)
        before = [entry for entry in self.now.seen if entry not in self.now.now]
        late = [entry for entry in before if entry not in self.past[0].seen] if self.adjoins else []
        corrected = -sum(delta for _, cell, delta in posts(late) if cell in claims)
        amounts["opening"] -= corrected
        rows = [{"line": "corrections", "amount": corrected if self.adjoins else None, "prior": None, **self.of(late, claims)}]
        for line, amount in amounts.items():
            entries = {"opening": [entry for entry in before if entry not in late], "closing": self.now.seen}.get(line, self.now.now)
            cells = {cell for cell in claims if line in ("opening", "closing", self.slot(cell))}
            rows.append({"line": line, "amount": amount, "prior": self.prior(lambda view: self.net(view)[line]), **self.of(entries, cells)})
        return [rows[1], rows[0], *rows[2:]]

    def share_costs(self):
        pools = collections.defaultdict(lambda: [0, []])
        for cell in self.cells:
            closing, stands = self.now.closing[cell], kind(cell).line in ("plant", "in-service")
            if carries(cell):
                pools[stands, cell.item, cell.place, cell.lot][0] += closing
            elif shelved(cell) and closing > 0:
                pools[stands, good(cell.unit), cell.place, cell.lot][1].append(cell)
        return collections.Counter({cell: part for cost, cells in pools.values() for cell, part in zip(cells, shared(cost, [self.now.closing[cell] for cell in cells]))})

    def pile(self, cell):
        if carries(cell):
            return cell.item, cell.place
        return (good(cell.unit), cell.place) if kind(cell).element in ("held", "in", "out") else None

    def resources(self):
        rows, held = [], lambda balances, cells: sum(balances[cell] for cell in cells)
        for (item, place), cells in self.grouped(self.pile):
            units, worth, inside = [cell for cell in cells if shelved(cell)], [cell for cell in cells if carries(cell)], set(cells)
            cost, ways, moved = {"opening": held(self.now.opening, worth), "added": 0, "released": 0, "moved": 0}, {"in": {}, "out": {}}, 0
            for m in (m for entry in self.now.now for m in entry.moves):
                for cell, other, delta in ((m.source, m.target, -m.amount), (m.target, m.source, m.amount)):
                    if cell in inside and carries(cell):
                        if carries(other) and other.item == item:
                            cost["moved"] += delta
                        else:
                            cost["added" if delta > 0 else "released"] += m.amount
                    elif cell in inside and cell.unit.startswith("item:"):
                        moved += delta if not carries(other) and self.pile(other) not in (None, (item, place)) else 0
                        if kind(cell).element in ways:
                            way = ways[kind(cell).element]
                            way[kind(cell).line] = way.get(kind(cell).line, 0) + side(cell) * delta
            cost["closing"] = held(self.now.closing, worth)
            unpriced = sum(self.now.closing[cell] for cell in cells if kind(cell).element == "held" and cell.unit.startswith("unpriced:"))
            prior = self.prior(lambda view: {"closing": held(view.closing, units), "cost": held(view.closing, worth)})
            opening, closing = held(self.now.opening, units), held(self.now.closing, units)
            figures = (*cost.values(), opening, closing, moved, unpriced, *ways["in"].values(), *ways["out"].values(), *(sum(map(abs, past.values())) for past in (prior or {}).values()))
            if not any(figures):
                continue
            states = collections.Counter()
            for cell in units:
                states[kind(cell).line] += self.now.closing[cell]
            spot = self.spots.get((item, place, ""))
            rows.append({**given(item=item, place=place), "opening": opening, "in": nonzero(ways["in"]), "out": nonzero(ways["out"]), "moved": moved, "closing": closing,
                         "states": nonzero(states), "cost": {key: amount for key, amount in cost.items() if amount or key != "moved"}, **({"unpriced": unpriced} if unpriced else {}),
                         "counted": spot and spot["counted"], "countedMs": spot and spot["last"], "prior": prior, **self.of(self.now.seen, set(units or worth))})
        return rows

    def custody(self):
        rows = []
        for cell in self.cells:
            moved = [delta for _, mine, delta in posts(self.now.now) if mine == cell]
            if kind(cell).code == "held:custody" and cell.unit.startswith("item:") and (moved or self.now.opening[cell]):
                rows.append({"item": good(cell.unit), **named(cell), "opening": self.now.opening[cell], "received": sum(delta for delta in moved if delta > 0),
                             "returned": -sum(delta for delta in moved if delta < 0), "closing": self.now.closing[cell]})
        return rows

    def find_gaps(self):
        cleared, gaps, unexplained = collections.Counter(), {}, lambda cell: kind(cell).code in UNEXPLAINED
        for m in (m for entry in self.now.seen for m in entry.moves if m.clears):
            cleared[m.clears] += m.amount
        for name, m in self.moves.items():
            found, left = unexplained(m.source), m.amount - cleared[name]
            if m.entry not in self.now.seen or m.clears or found == unexplained(m.target) or left <= 0:
                continue
            cell, other = (m.source, m.target) if found else (m.target, m.source)
            credits = cell.unit == "cr" and kind(other).line not in ("stock", "plant", "work-in-progress")
            item = "" if credits else good(cell.unit) or cell.item
            gap = gaps.setdefault((self.rank[m.entry], found, not credits, item, cell.place, cell.lot), {"units": 0, "booked": None})
            gap["units"] += left if credits or cell.unit.startswith("item:") else 0
            if cell.unit == "cr":
                gap["booked"] = (gap["booked"] or 0) + left
        worth = lambda key, gap: self.at_average(key[3], gap["units"]) if gap["booked"] is None else gap["booked"]
        return [Gap(self.entries[key[0]], *key[1:], gap["units"], gap["booked"], worth(key, gap)) for key, gap in sorted(gaps.items())]

    def at_average(self, item, units):
        mine = lambda cell: carries(cell) and cell.item == item
        cost = sum(self.now.opening[cell] for cell in self.cells if mine(cell))
        cost += sum(m.amount for entry in self.now.now for m in entry.moves if mine(m.target) and not mine(m.source))
        known = sum(self.now.opening[cell] for cell in self.cells if shelved(cell) and good(cell.unit) == item)
        known -= sum(self.now.turnover[cell] for cell in self.cells if kind(cell).element == "in" and kind(cell).code != "in:found" and cell.unit == f"item:{item}")
        return -(-units * cost // known) if known > 0 and cost > 0 else None

    def find_counts(self):
        things, spots, marks = {cell.lot for cell in self.cells if kind(cell).code == "held:service"} - {""}, {}, collections.defaultdict(collections.Counter)
        key = lambda item, at: (item, "" if at.lot in things else at.place, at.lot)

        def spot(item, cell):
            return spots.setdefault(key(item, cell), {"item": item, "place": cell.place, "lot": cell.lot, "books": 0, "cost": 0, "counted": None, "last": None, "difference": 0, "times": []})
        for entry, cell, delta in posts(self.now.seen):
            if kind(cell).code == "memo:counted" and cell.unit == "count":
                marks[cell][entry.effective] += delta
        for cell, sums in sorted(marks.items()):
            times = sorted(nonzero(sums))
            if times:
                here, unit = spot(cell.item, cell), f"item:{cell.item}" if cell.item else "cr"
                if here["last"] is None or here["last"] <= times[-1]:
                    level = [self.now.closing[mark] for mark in self.cells if kind(mark).code == "memo:counted" and (mark.unit, mark.place, mark.lot) == (unit, cell.place, cell.lot)]
                    here["counted"], here["last"] = sum(level), times[-1]
                here["times"] = sorted(here["times"] + times)
        shelf = [("" if own(cell) else good(cell.unit), cell) for cell in self.cells if own(cell) or shelved(cell)]
        for item, cell in shelf:
            if kind(cell).code in ("asset:cash", "held:free"):
                spot(item, cell)
        for item, cell in shelf:
            here = spots.get(key(item, cell))
            if here:
                here["books"] += self.now.closing[cell]
                here["cost"] += self.now.closing[cell] if own(cell) else self.cost[cell]
                here["place"] = cell.place if self.now.closing[cell] else here["place"]
        for gap in self.gaps:
            here = spots.get(key(gap.item, gap))
            if here and here["last"] == gap.entry.effective:
                here["difference"] += gap.units if gap.found else -gap.units
        for here in spots.values():
            fresh = here["last"] is not None and here["last"] + self.limits["freshMs"] >= self.now.end
            here["state"] = "never" if here["last"] is None else "old" if not fresh else "differs" if here["difference"] else "agrees"
            here["what"] = "credits" if not here["item"] else "equipment" if here["lot"] in things else "goods"
        return dict(sorted(spots.items()))

    def counts(self):
        return [{"what": spot["what"], **given(item=spot["item"], place=spot["place"], lot=spot["lot"]), "books": spot["books"], "cost": spot["cost"], "counted": spot["counted"],
                 "countedMs": spot["last"], "difference": None if spot["last"] is None else spot["difference"], "state": spot["state"]}
                for spot in self.spots.values() if spot["books"] or spot["difference"] or spot["counted"]]

    def trust(self):
        now, flows, counted = [gap for gap in self.gaps if gap.entry in self.now.now], list(self.flows(self.now)), []
        sides = lambda goods: {way: sum(gap.worth or 0 for gap in now if gap.goods == goods and gap.found == (way == "found")) for way in ("found", "missing")}
        received, paid = (sum(flow.amount for flow in flows if flow.inward == inward) for inward in (True, False))
        for what in ("credits", "goods", "equipment"):
            spots = [spot for spot in self.spots.values() if spot["what"] == what]
            last, books = [spot["last"] for spot in spots if spot["last"] is not None], sum(spot["cost"] for spot in spots)
            if last or books:
                counted.append({"what": what, "books": books, "counted": sum(spot["cost"] for spot in spots if spot["state"] in ("agrees", "differs")),
                                "firstMs": min(last, default=None), "lastMs": max(last, default=None)})
        gaps = sum(gap.worth or 0 for gap in now)
        return {"share": 0 if not gaps else -(-gaps * 10_000 // (received + paid)) if received + paid else None, "limit": self.limits["unexplained"], "gaps": gaps,
                "credits": sides(False), "goods": sides(True), "unknown": sum(gap.worth is None for gap in now), "received": received, "paid": paid, "counted": counted}

    def find_jobs(self):
        name = lambda cell: cell.account.removeprefix("memo:open:") if re.match(r"memo:open:(?!busy$|product)", cell.account) else None
        jobs = {}
        for cell in self.cells:
            if name(cell) and self.now.closing[cell] > 0 and cell.lot not in jobs:
                mine = [other for other in self.cells if other.lot == cell.lot and self.now.closing[other]]
                summed = lambda keep: sum(self.now.closing[other] for other in mine if keep(other))
                units = lambda keep: [{"item": item, "units": summed(lambda other: keep(other) and other.unit == f"item:{item}")}
                                      for item in dict.fromkeys(good(other.unit) for other in mine if keep(other) and other.unit.startswith("item:"))]
                starts = [entry for entry in self.entries if entry in self.now.seen and any(delta > 0 and end.lot == cell.lot and name(end) for end, delta in ends(entry.moves))]
                busy = [m.target.lot for entry in reversed(starts) for m in entry.moves if m.target.account == "memo:open:busy"]
                last = max(entry.effective for entry in self.now.seen if cell.lot in (entry.at["lot"], *(end.lot for end, _ in ends(entry.moves))))
                told = lambda name: next((entry.at[name] for entry in starts if entry.at[name]), "")
                state = "unresolved" if name(cell) == "unresolved" else "unfinished" if last + self.limits["idleMs"] < self.now.end else "running"
                jobs[cell.lot] = {"lot": cell.lot, "kind": name(cell), "place": cell.place, "purpose": cell.purpose, "actor": told("actor"), "party": cell.party or told("party"),
                                  "with": next(iter(busy), ""), "state": state, "sinceMs": starts[-1].effective, "lastMs": last,
                                  "cost": summed(lambda other: kind(other).line == "work-in-progress" or other.account.startswith("asset:plant:building")),
                                  "goods": sum(self.cost[other] for other in mine), "credits": summed(lambda other: kind(other).line == "restricted"),
                                  "toPay": summed(lambda other: kind(other).code == "memo:committed"),
                                  "inside": units(lambda other: kind(other).element == "held" or kind(other).code == "held:custody"),
                                  "makes": units(lambda other: other.account.startswith("memo:open:product"))}
        return list(jobs.values())

    def jobs(self):
        words = ("lot", "kind", "place", "purpose", "actor", "party", "with")
        return [{key: value for key, value in job.items() if value or key not in words} for job in self.running]

    def find_hours(self):
        ships, seen, timed = {}, [entry for entry in self.entries if entry in self.now.seen], lambda cell: kind(cell).element == "time"
        flown = {cell.lot for _, cell, _ in posts(seen) if timed(cell)}
        for entry, cell, delta in posts(seen):
            service = kind(cell).code == "held:service" and cell.unit.startswith("item:") and cell.lot
            if service:
                ship = ships.setdefault(cell.lot, {"ship": cell.lot, "kind": good(cell.unit), "place": "", "owned": 0, "here": False, "last": None, "pilot": ""})
                if ship["kind"] == good(cell.unit):
                    ship["owned"] += delta * (self.now.end - max(entry.effective, self.now.start))
                    ship["here"], ship["place"] = delta > 0, cell.place if delta > 0 else ship["place"]
            if (service or timed(cell) or cell.account == "memo:open:busy") and cell.lot in ships:
                ships[cell.lot].update(last=entry.effective, pilot=entry.at["actor"] or ships[cell.lot]["pilot"])
        kinds = {ships[lot]["kind"] for lot in flown if lot in ships}
        acts = [(entry, cell, delta) for entry, cell, delta in posts(self.now.now) if kind(cell).line in ACTS]
        rows = []
        for ship in (ships[lot] for lot in sorted(ships)):
            ship["cost"] = sum(self.cost[cell] for cell in self.cells if cell.lot == ship["ship"] and kind(cell).code == "held:service")
            ship["acts"] = [act for act in acts if act[1].lot == ship["ship"]]
            if ship["kind"] in kinds and (ship["owned"] or sum(delta for _, _, delta in ship["acts"])):
                rows.append(ship)
        others = [act for act in acts if act[1].lot not in ships]
        return rows + [{"ship": "", "acts": [act for act in others if act[1].actor == pilot]} for pilot in sorted({cell.actor for _, cell, _ in others})]

    def hours(self):
        rows = []
        for ship in self.flown:
            sums = {act: sum(delta for _, cell, delta in ship["acts"] if kind(cell).line == act) for act in ACTS}
            recorded = sum(sums.values())
            owned = {"owned": ship["owned"], "notRecorded": ship["owned"] - recorded, "lastMs": ship["last"]} if ship["ship"] else {}
            rows.append({**given(ship=ship["ship"], kind=ship.get("kind"), place=ship.get("place")), "pilots": sorted({cell.actor for _, cell, _ in ship["acts"] if cell.actor}),
                         **sums, "recorded": recorded, **owned, **self.trail((entry, delta) for entry, _, delta in ship["acts"])})
        return rows

    def cut(self, name, about, extra):
        rows, tree = [], self.trees[name]
        gained = lambda balances, cells, *elements: -sum(balances[cell] for cell in cells if kind(cell).element in elements)
        for node in tree.nodes.values():
            under, mine = tree.under(node.name), [cell for cell in self.cells if getattr(cell, name) == node.name]
            cells = [cell for cell in self.cells if getattr(cell, name) in under]
            revenue, cost = gained(self.now.turnover, cells, "revenue"), -gained(self.now.turnover, cells, "expense")
            direct, more, prior = gained(self.now.turnover, mine, *EARNED), extra(cells, mine), self.prior(lambda view: gained(view.turnover, cells, *EARNED))
            told = more.get("toDate", {}).values() if name == "purpose" else ()
            if not any((revenue, cost, direct, *(prior or {}).values(), *(amount for amount in (*told, *more.values()) if isinstance(amount, int)))) and not (name == "purpose" and node.row):
                continue
            lines = [{"line": CHART[head].line, "amount": gained(self.now.turnover, [cell for cell in cells if kind(cell).head == head], *EARNED)} for head in range(len(CHART))]
            rows.append({**given(id=node.name, parent=node.parent), **about(node), "lines": [line for line in lines if line["amount"]], "revenue": revenue, "cost": cost,
                         "net": revenue - cost, "direct": direct, **more, "prior": prior, **self.of(self.now.now, {cell for cell in cells if earned(cell)})})
        return rows

    def in_force(self, purpose):
        rules = [rule for rule in purpose.get("revisions", []) if int(rule["effectiveMs"]) <= self.now.end and int(rule["admittedMs"]) <= self.now.known]
        return rules[-1] if rules else None

    def purposes(self):
        def about(node):
            rule, ceiling = self.in_force(node.row) if node.row else None, {}
            if rule and rule.get("ceiling") is not None:
                cells = [cell for cell in self.cells if cell.purpose in self.trees["purpose"].under(node.name)]
                used = sum(self.now.closing[cell] for cell in cells if kind(cell).element == "expense" or kind(cell).code == "memo:committed" and cell.unit == "cr")
                ceiling = {"ceiling": int(rule["ceiling"]), "left": int(rule["ceiling"]) - used}
            return {**(given(title=node.row["title"], level=node.row["level"], aim=node.row["aim"]) if node.row else {}), **(given(status=rule["status"], officer=rule["officer"]) if rule else {}), **ceiling}

        def extra(cells, mine):
            revenue, cost = (sum(side(cell) * self.now.closing[cell] for cell in cells if kind(cell).element == element) for element in EARNED)
            return {"toDate": {"revenue": revenue, "cost": cost, "net": revenue - cost}, "committed": sum(self.now.closing[cell] for cell in cells if kind(cell).code == "memo:committed" and cell.unit == "cr")}
        return self.cut("purpose", about, extra)

    def places(self):
        holds = lambda cells: sum(self.now.closing[cell] for cell in cells if kind(cell).element == "asset")
        return self.cut("place", lambda node: given(kind=node.row["kind"]) if node.row else {}, lambda cells, mine: {"holds": holds(cells), "directHolds": holds(mine)})

    def parties(self):
        owed = lambda cells, way: sum(side(cell) * self.now.closing[cell] for cell in cells if owing(cell) == way)
        return self.cut("party", lambda node: given(kind=node.row["kind"]) if node.row else {}, lambda cells, mine: {"owedToUs": owed(cells, "owed-to-us"), "owedByUs": owed(cells, "owed-by-us")})

    def outcomes(self):
        rows, tree = [], self.trees["purpose"]
        metric = lambda cell: cell.unit.partition(":")[2] if kind(cell).code == "outcome:achieved" else None
        for node in tree.nodes.values():
            goals, under = {goal["metric"]: int(goal["amount"]) for goal in (node.row or {}).get("goals", [])}, tree.under(node.name)
            to_date = bool(node.row) and node.row["level"] in ("project", "order")
            cost = sum((self.now.closing if to_date else self.now.turnover)[cell] for cell in self.cells if kind(cell).element == "expense" and cell.purpose in under)
            for name in sorted({*goals, *(metric(cell) for cell in self.cells if metric(cell) and cell.purpose in under)}):
                cells, goal = {cell for cell in self.cells if metric(cell) == name and cell.purpose in under}, goals.get(name) or None
                entries = [entry for entry in (self.now.seen if to_date else self.now.now) if any(cell in cells for cell, _ in ends(entry.moves))]
                achieved, prior = sum(delta for _, cell, delta in posts(entries) if cell in cells) if entries else None, self.prior(lambda view: sum(view.turnover[cell] for cell in cells))
                if name not in goals and not entries and not any((prior or {}).values()) and not sum(self.now.closing[cell] for cell in cells):
                    continue
                state = "no-goal" if goal is None else "unknown" if achieved is None else "reached" if achieved >= goal else "short"
                rows.append({**given(purpose=node.name), "metric": name, "goal": goal, "span": "to-date" if to_date else "period", "achieved": achieved,
                             "missing": None if None in (goal, achieved) else max(goal - achieved, 0), "state": state, "cost": cost, "prior": prior, **self.of(entries, cells)})
        return rows

    def members(self):
        rows, ways = [], {"equity:contributed": "paidIn", "equity:distributed": "takenOut", "expense:labor": "paidForWork"}
        way = lambda cell: ways.get(kind(cell).code) or ("owed" if owing(cell) in ("owed-to-us", "owed-by-us") else None)
        for member in sorted(name for name, sort in self.kinds.items() if sort == "member"):
            cells, sums = {cell for cell in self.cells if cell.party == member and way(cell)}, dict.fromkeys((*ways.values(), "owed"), 0)
            for cell in cells:
                sums[way(cell)] += {"owed": -self.now.closing[cell], "paidIn": -self.now.turnover[cell]}.get(way(cell), self.now.turnover[cell])
            purses = [name for name in self.trees["place"].nodes if name.split(":")[-1] == member]
            holds = sum(self.now.closing[cell] for cell in self.cells if kind(cell).element == "asset" and cell.place in purses) if purses else None
            worked = sum(self.now.turnover[cell] for cell in self.cells if cell.actor == member and kind(cell).line in ("working", "travelling"))
            spent = collections.Counter()
            for cell in self.cells:
                if cell.actor == member and kind(cell).code == "operator:spent" and self.now.turnover[cell]:
                    spent[cell.unit] += self.now.turnover[cell]
            if any(sums.values()) or holds or worked or spent:
                rows.append({"member": member, **sums, "holds": holds, "worked": worked, "spent": dict(spent), **self.of(self.now.now, cells)})
        return rows

    def issues(self):
        return self.grouped(lambda cell: (cell.unit, cell.lot) if cell.account.startswith("holder:") else None)

    def instruments(self):
        rows = []
        for (unit, lot), cells in self.issues():
            holders, outstanding = [cell for cell in cells if kind(cell).code == "holder:register"], [cell for cell in cells if kind(cell).code == "holder:outstanding"]
            moves = [m for entry in self.now.now for m in entry.moves if m.source in cells]
            moved = lambda source, target: sum(m.amount for m in moves if (m.source in holders, m.target in holders) == (source, target))
            detail = []
            for cell in holders:
                turns = [delta for _, mine, delta in posts(self.now.now) if mine == cell]
                if self.now.opening[cell] or self.now.closing[cell]:
                    detail.append({**given(party=cell.party), "opening": self.now.opening[cell], "in": sum(delta for delta in turns if delta > 0), "out": -sum(delta for delta in turns if delta < 0),
                                   "closing": self.now.closing[cell]})
            opening, closing = (sum(balances[cell] for cell in holders) for balances in (self.now.opening, self.now.closing))
            rows.append({"unit": unit, **given(lot=lot), "opening": opening, "issued": moved(False, True), "retired": moved(True, False), "transferred": moved(True, True), "closing": closing,
                         "outstanding": -sum(self.now.closing[cell] for cell in outstanding), "holders": sum(self.now.closing[cell] != 0 for cell in holders), "detail": detail})
        return rows

    def outsiders(self):
        net, live = self.net(self.now)["closing"], []
        for (unit, lot), cells in self.issues():
            holders = [cell for cell in cells if kind(cell).code == "holder:register"]
            shares, outstanding = sum(self.now.closing[cell] for cell in holders), -sum(self.now.closing[cell] for cell in cells if cell not in holders)
            if unit.startswith("share:") and (shares or outstanding):
                live.append((unit, shares, outstanding, sum(self.now.closing[cell] for cell in holders if self.kinds.get(cell.party) not in ("self", "member"))))
        if len(live) != 1:
            return {"netAssets": net, **dict.fromkeys(("shares", "held", "amount"), None if live else 0)}
        unit, shares, outstanding, held = live[0]
        amount = shared(net, [held, shares - held])[0] if shares == outstanding and 0 <= held <= shares else None
        return {"netAssets": net, "unit": unit, "shares": shares, "held": held, "amount": amount}

    def funds(self):
        rows = []
        for cell in (cell for cell in self.cells if kind(cell).line == "restricted"):
            turns = [(other, delta) for entry in self.now.now for m in entry.moves for mine, other, delta in ((m.source, m.target, -m.amount), (m.target, m.source, m.amount)) if mine == cell]
            received, paid = (sum(abs(delta) for other, delta in turns if not own(other) and (delta > 0) == into) for into in (True, False))
            moved = sum(delta for other, delta in turns if own(other))
            row = {"opening": self.now.opening[cell], "received": received, "paid": paid, "moved": moved, "closing": self.now.closing[cell]}
            if any(row.values()):
                rows.append({**named(cell), **row, **self.of(self.now.now, {cell})})
        return rows

    def claims(self):
        rows, days = [], collections.Counter()
        for cell in self.cells:
            if kind(cell).code == "memo:due":
                days[cell.lot, cell.party] += self.now.closing[cell]
        for cell in (cell for cell in self.cells if owing(cell) and self.now.closing[cell]):
            turned, way = side(cell) * self.now.closing[cell] < 0, owing(cell)
            mine = [(entry, side(cell) * delta) for entry in self.entries if entry in self.now.seen for end, delta in ends(entry.moves) if end == cell]
            ups, gone = [(entry.effective, abs(delta)) for entry, delta in mine if (delta < 0) == turned], sum(abs(delta) for _, delta in mine if (delta < 0) != turned)
            left = []
            for time, amount in ups:
                left.append((time, amount - min(gone, amount)))
                gone -= min(gone, amount)
            left = [(time, amount) for time, amount in left if amount]
            sign = -1 if turned and way not in ("owed-to-us", "owed-by-us") else 1
            way = {"owed-to-us": "owed-by-us", "owed-by-us": "owed-to-us"}.get(way, way) if turned else way
            due, ages = days[cell.lot, cell.party] if days[cell.lot, cell.party] > 0 else None, dict.fromkeys(AGES, 0)
            for time, amount in left:
                ages[next(name for name, most in AGES.items() if self.now.end - time <= most * DAY)] += sign * amount
            late = [amount for time, amount in left if (due < self.now.end if due is not None else self.now.end - time > self.limits["idleMs"])] if way in WAITS else []
            rows.append({"cell": cell, "ages": ages, "kind": way, "line": kind(cell).line, "account": cell.account, **named(cell), "unit": cell.unit, "amount": sign * sum(amount for _, amount in left),
                         "sinceMs": min(time for time, _ in left), "dueMs": due, "lastMs": mine[-1][0].effective, "late": sign * sum(late), **self.of(self.now.seen, {cell})})
        return rows

    def open(self):
        return [{key: value for key, value in row.items() if key not in ("cell", "ages")} for row in self.claims()]

    def ageing(self):
        groups = collections.defaultdict(list)
        for row in self.claims():
            groups[row["kind"], row["line"], row["unit"]].append(row)
        summed = lambda rows, key: sum(row[key] for row in rows)
        return [{"kind": way, "line": line, "unit": unit, "contracts": len(rows), "amount": summed(rows, "amount"), "late": summed(rows, "late"),
                 "ages": {name: sum(row["ages"][name] for row in rows) for name in AGES}} for (way, line, unit), rows in sorted(groups.items())]

    def keeper(self, place):
        name = place.split(":")[-1]
        return [name] if name in self.kinds else []

    def whom(self, place, moved):
        sums, keeper = collections.Counter(), self.keeper(place)
        for entry, amount in moved:
            sums[entry.at["actor"]] += amount
        others = sorted((name for name in sums if name and name not in keeper), key=lambda name: (-sums[name], name))
        return (keeper + others)[:3]

    def questions(self):
        rows = [*self.about_gaps(), *self.about_counts(), *self.about_blanks(), *self.about_claims(), *self.about_work(), *self.about_words()]
        words = ("unit", "place", "item", "lot", "purpose", "party")
        rows = [{"worth": None, **dict.fromkeys(words, ""), "sinceMs": None, "count": 1, "names": [], "whom": [], **row} for row in rows]
        rows.sort(key=lambda row: (row["worth"] is None, -(row["worth"] or 0), row["kind"], *(row[name] for name in ("place", "item", "lot", "purpose", "party"))))
        for row in rows:
            row["names"], row["whom"] = row["names"][:self.refs], [name for name in row["whom"] if name]
        return [{key: value for key, value in row.items() if value or key not in words} for row in rows]

    def about_gaps(self):
        piles = collections.defaultdict(list)
        for gap in self.gaps:
            piles[gap.goods, gap.item, gap.place, gap.lot, gap.found].append(gap)
        for (goods, item, place, lot, found), gaps in piles.items():
            seen, spot = gaps[-1].entry.effective, self.spots.get((item, "" if (item, "", lot) in self.spots else place, lot))
            since = max((time for time in (spot["times"] if spot else []) if time < gaps[0].entry.effective), default=None)
            here = lambda cell: (shelved(cell) and good(cell.unit) == item if goods else own(cell)) and (cell.place, cell.lot) == (place, lot)
            moved = [(entry, abs(delta)) for entry, cell, delta in posts(self.now.seen) if here(cell) and (since is None or entry.effective > since) and entry.effective <= seen]
            worths = [gap.worth for gap in gaps]
            yield {"kind": "found" if found else "missing", "worth": None if None in worths else sum(worths), "amount": sum(gap.units for gap in gaps), "unit": "units" if goods else "cr", "place": place,
                   "item": item, "lot": lot, "sinceMs": since, "seenMs": seen, "count": len(gaps), "names": [gap.entry.id for gap in gaps], "whom": self.whom(place, moved)}

    def about_counts(self):
        places = collections.defaultdict(list)
        for spot in self.spots.values():
            if spot["state"] in ("old", "never") and spot["books"]:
                places[spot["place"]].append(spot)
        for place, spots in sorted(places.items()):
            spots.sort(key=lambda spot: -spot["cost"])
            last, moved = [spot["last"] for spot in spots], [(entry, 1) for entry, cell, _ in posts(self.now.seen) if (own(cell) or shelved(cell)) and cell.place == place]
            names = [spot["lot"] if spot["what"] == "equipment" or spot["lot"] and spot["lot"] in {ship["ship"] for ship in self.flown} else spot["item"] or "credits" for spot in spots]
            yield {"kind": "uncounted", "worth": sum(spot["cost"] for spot in spots), "place": place, "sinceMs": None if None in last else min(last), "count": len(spots), "names": names,
                   "whom": self.whom(place, moved)}

    def about_blanks(self):
        blanks = [(row["item"], row.get("place", ""), row["unpriced"]) for row in self.resources() if "unpriced" in row]
        for item, rows in itertools.groupby(blanks, key=lambda row: row[0]):
            rows = list(rows)
            yield {"kind": "unpriced", "item": item, "unit": "units", "amount": sum(units for _, _, units in rows), "count": len(rows), "names": [place for _, place, _ in rows]}

    def about_claims(self):
        for row in self.claims():
            ask = {"owed-to-us": "late", "claimed": "late", "owed-by-us": "overdue", "promised-to-pay": "overdue", "promised-to-deliver": "overdue"}.get(row["kind"])
            if ask and row["late"]:
                credits, cell = row["unit"] == "cr", row["cell"]
                yield {"kind": ask, "worth": row["late"] if credits else None, "amount": row["late"], "unit": "cr" if credits else "units", "item": good(row["unit"]), "lot": cell.lot, "purpose": cell.purpose,
                       "party": cell.party, "sinceMs": row["sinceMs"] if row["dueMs"] is None else row["dueMs"], "whom": [cell.party]}

    def about_work(self):
        for job in self.running:
            if job["state"] != "running":
                yield {"kind": job["state"], "worth": job["cost"] + job["goods"] + job["credits"], "place": job["place"], "lot": job["lot"], "purpose": job["purpose"], "party": job["party"],
                       "sinceMs": job["lastMs"], "whom": [job["actor"]]}
        for ship in self.flown:
            if ship["ship"] and ship["here"] and ship["last"] + self.limits["idleMs"] < self.now.end:
                yield {"kind": "unseen", "worth": ship["cost"], "place": ship["place"], "item": ship["kind"], "lot": ship["ship"], "sinceMs": ship["last"], "whom": [ship["pilot"]]}

    def about_words(self):
        aimless = [(entry, sum(abs(delta) for cell, delta in ends(entry.moves) if earned(cell) and not cell.purpose)) for entry in self.entries if entry in self.now.now and self.policy.get("purposes")]
        hidden = lambda entry: (entry.admitted or 0) > self.now.known or (entry.effective or 0) > self.now.end
        undated = [(entry, max((m.amount for m in entry.moves if m.source.unit == "cr"), default=0)) for entry in self.entries if None in (entry.effective, entry.admitted) and not hidden(entry)]
        for name, found in (("no-purpose", [row for row in aimless if row[1]]), ("no-time", undated)):
            for actor in sorted({entry.at["actor"] for entry, _ in found}):
                mine = [(entry, worth) for entry, worth in found if entry.at["actor"] == actor]
                yield {"kind": name, "worth": sum(worth for _, worth in mine), "sinceMs": mine[0][0].effective, "count": len(mine), "names": [entry.id for entry, _ in mine], "whom": [actor]}
        for row in self.outcomes():
            purpose = self.trees["purpose"].nodes[row.get("purpose", "")].row
            rule = self.in_force(purpose) if purpose else None
            if row["state"] == "unknown" and (rule["status"] == "active" if rule else not purpose.get("revisions")):
                yield {"kind": "no-result", "amount": row["goal"], "item": row["metric"], "purpose": row["purpose"], "whom": [rule["officer"]] if rule else []}

    def notes(self):
        rows, moved = [{"about": "group", "amount": None, "names": sorted_as(self.policy, self.refs)}, {"about": "cost", "amount": None, "names": []}], lambda keep: [
            (entry, m.amount) for entry in self.entries for m in entry.moves if kind(m.source).element in MONEY and keep(entry, m)]

        def tell(about, parts):
            if parts:
                rows.append({"about": about, "amount": sum(amount for _, amount in parts), "names": self.trail(parts)["entries"]})
        tell("estimates", moved(lambda entry, m: entry in self.now.seen and m.basis == "estimated"))
        booked = sum(gap.booked or 0 for gap in self.gaps)
        if booked:
            rows.append({"about": "gaps", "amount": booked, "names": [gap.entry.id for gap in self.gaps][:self.refs]})
        if self.gained(self.now, lambda row: not row.repeats):
            rows.append({"about": "once", "amount": self.gained(self.now, lambda row: not row.repeats), "names": []})
        claims = self.claims()
        promised = [row for row in claims if row["kind"] in ("promised-to-pay", "promised-to-deliver") and row["unit"] == "cr"]
        if sum(row["amount"] for row in promised):
            rows.append({"about": "promises", "amount": sum(row["amount"] for row in promised), "names": [row["cell"].lot for row in promised][:self.refs]})
        pledged = [row["cell"].lot for row in claims if row["kind"] == "pledged-by-us"]
        if pledged:
            rows.append({"about": "security", "amount": None, "names": pledged})
        buyers = collections.Counter()
        for cell in self.cells:
            if kind(cell).element == "revenue" and self.now.turnover[cell]:
                buyers[cell.party] -= self.now.turnover[cell]
        close = sorted(name for name in buyers if self.kinds.get(name) == "related")
        if close:
            rows.append({"about": "related", "amount": sum(buyers[name] for name in close), "names": close[:self.refs]})
        most = min((name for name in buyers if name), key=lambda name: (-buyers[name], name), default=None)
        if most and 2 * buyers[most] > sum(buyers.values()):
            rows.append({"about": "buyers", "amount": buyers[most], "names": [most]})
        tell("later", moved(lambda entry, m: entry.effective is not None and entry.effective <= self.now.end and (entry.admitted or 0) > self.now.known))
        if self.adjoins:
            tell("corrections", moved(lambda entry, m: entry in self.now.seen and entry not in self.now.now and entry not in self.past[0].seen))
        return rows

    def trial(self):
        rows = []
        for (_, account, unit), cells in self.grouped(lambda cell: (cell.at, cell.account, cell.unit)):
            turns = [(entry, delta) for entry, cell, delta in posts(self.now.now) if cell in cells]
            debits, credits = sum(delta for _, delta in turns if delta > 0), -sum(delta for _, delta in turns if delta < 0)
            opening = sum(self.now.opening[cell] for cell in cells)
            if opening or debits or credits:
                rows.append({"account": account, "unit": unit, "element": kind(cells[0]).element, "line": kind(cells[0]).line, "opening": opening, "debits": debits, "credits": credits,
                             "closing": opening + debits - credits, **self.trail((entry, abs(delta)) for entry, delta in turns)})
        return rows


def sorted_as(policy, refs):
    return [party["id"] for party in policy.get("parties", []) if party["kind"] in ("self", "member")][:refs]
