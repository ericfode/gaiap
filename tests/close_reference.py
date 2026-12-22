"""A second close in plain Python, written from docs/statement.md, to compare with gaiap close"""

import collections
import fractions
import functools
import hashlib
import itertools
import json
import pathlib
import re

from close_listed import Listed
from close_public import public
from close_waiting import Waiting, runs_from

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIMS = ("place", "item", "lot", "purpose", "actor", "party")
MARKS = dict(zip("pilqaw", DIMS))
BASES = ("observed", "agreed", "allocated", "estimated", "asserted", "unexplained")
CREDIT = ("liability", "equity", "revenue", "in")
MONEY = ("asset", "liability", "equity", "revenue", "expense")
DAY = 86_400_000
PARTIES = ("self", "member", "related", "independent", "autonomous", "authority", "unknown")
Class = collections.namedtuple("Class", "at code element line activity contra repeats takes")
Cell = collections.namedtuple("Cell", ("unit", "account") + DIMS)
Move = collections.namedtuple("Move", "amount a b basis clears")
Post = collections.namedtuple("Post", "entry move cell delta basis")
Root = collections.namedtuple("Root", "entry index rest inward open end")
Count = collections.namedtuple("Count", "entry time seen before after")
Open = collections.namedtuple("Open", "kind cell amount wrong since due evidence runs idle came late renewed ages pieces rests parts cost gone waits")
GROUPS = {"revenue": "sales services", "support": "support grants", "cost-of-sales": "cost-of-sales",
          "operating-cost": "fuel supplies upkeep labor fees freight insurance depreciation idle-capacity waste uncollectible penalties aid-given other-costs",
          "impairment": "impairment", "loss": "casualties shrinkage", "recovery": "recoveries", "windfall": "disposal-gains",
          "finance": "finance-income finance-cost", "tax": "tax"}
GROUP = {line: name for name, lines in GROUPS.items() for line in lines.split()}
ACTIVITIES = {"Operating": "operating", "Investing": "investing", "Financing": "financing", "Unidentified": "unidentified", "Internal": "brought-in"}
AGES = (("day", DAY), ("three-days", 3 * DAY), ("week", 7 * DAY), ("month", 30 * DAY), ("older", None))
KINDS = {"asset:receivable": "owed-to-us", "asset:advance": "owed-to-us", "asset:lent": "owed-to-us", "asset:allowance": "allowance", "asset:restricted": "tied-up",
         "asset:wip": "tied-up", "held:reserved": "tied-up", "held:transit": "tied-up", "held:job": "tied-up", "held:away": "tied-up", "held:custody": "held-for-others",
         "in:found": "found", "out:missing": "missing", "memo:committed": "promised-to-pay", "memo:promised": "promised-to-deliver", "memo:claimed": "claimed",
         "memo:exposed": "exposed"}
FREE, ASIDE, SERVES = range(3)
RESTING = ("owed-to-us", "tied-up", "claimed", "work", "found", "missing")
LEAVES = ("out:sold", "out:used", "out:lost", "out:given")
GONE = (*LEAVES, "out:missing")
ACTS = ("working", "travelling", "waiting", "idle", "offline")
NEEDS = {"unidentified-receipt": "the receipt, or who paid and why", "unidentified-payment": "the receipt, or who was paid and why",
         "missing-goods": "a record that shows where the goods went", "uncounted": "a first count", "stale-count": "a count younger than the age limit",
         "count-not-booked": "an entry for the difference between the count and the books", "no-clock": "the time it happened and the time it entered the books",
         "asserted": "a game record in place of the statement", "no-evidence": "a record for the entry", "suspected-repeat": "proof that these are two events and not one",
         "late-opening": "a count of the day on which the books began, or the balance of that day in a log of the game",
         "unknown-party": "the kind of this party, in the policy", "friend-owes": "the payment or the goods, by the cutoff", "outsider-owes": "the payment by the cutoff, or a record that the game holds the money",
         "friend-paid": "a record that it stays, or a close after the idle limit", "paid-in-lately": "a record that it stays, or a close after the idle limit", "dear-from-friend": "an independent price as high as what was paid, or a write-down",
         "round-trip": "the purchase booked as the return of the sale", "unpriced-cost": "what the goods cost",
         "impairment-indicated": "a write-down, or a better price that can be reached", "price-not-tested": "an independent bid for what is for sale, or use within three periods",
         "sits-still": "outside evidence that it will come back, or a write-down",
         "claimed-result": "a record of the result", "no-purpose": "what the work was for", "late-receipts": "a later cutoff, or receipts that come in time"}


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


@functools.lru_cache(None)
def of(cell):
    return BY_CODE[":".join(cell.account.split(":")[:2])]


@functools.lru_cache(None)
def head_of(line, element):
    return next(x.at for x in CHART if x.line == line and x.element == element)


def head(cell):
    return head_of(of(cell).line, of(cell).element)


def line_at(line):
    return next(x.at for x in CHART if x.line == line)


def natural(element, amount):
    return -amount if element in CREDIT else amount


def big(value):
    return None if value is None else str(value)


def word(text):
    return text or None


def first(*values):
    return next((v for v in values if v is not None), None)


def good(unit):
    kind, colon, name = unit.partition(":")
    return (name, kind == "unpriced") if colon and kind in ("item", "unpriced") else None


def real(cell):
    return good(cell.unit) is not None and not good(cell.unit)[1]


def is_equipment(cell):
    return of(cell).line == "plant" and not (cell.account + ":").startswith("asset:plant:building:")


def is_write_off(cell):
    return of(cell).code == "expense:impairment" and not (cell.account + ":").startswith("expense:impairment:disposal:")


def berth(cell):
    item = cell.item if of(cell).element == "asset" else good(cell.unit)[0]
    return (item, "", cell.lot) if cell.lot else (item, cell.place, "")


def on_shelf(cell):
    return of(cell).element == "held" and real(cell) and of(cell).code not in ("held:service", "held:job")


def share(cost, units, whole):
    return 0 if min(cost, units, whole) <= 0 else (2 * cost * min(units, whole) + whole) // (2 * whole)


def ends(m):
    return ((m.a, -m.amount), (m.b, m.amount))


def is_open(cell):
    return of(cell).line == "unidentified"


def is_product(cell):
    return of(cell).code == "memo:open" and cell.account.split(":")[2:3] == ["product"] and real(cell)


def is_contract(cell):
    return of(cell).code == "memo:open" and cell.account.split(":")[2:3] not in (["product"], ["busy"])


def is_cash(cell):
    return of(cell).line in ("cash", "restricted")


def earning(cell):
    return of(cell).element in ("revenue", "expense")


def sort_key(cell):
    return (of(cell).at,) + tuple(cell)


def cell_of(at, unit, end):
    takes = BY_CODE[":".join(end["account"].split(":")[:2])].takes
    dims = {d: (end[d] if d in end else at.get(d)) or "" for d in DIMS}
    return Cell(unit, end["account"], *(dims[d] if any(MARKS[m] == d for m in takes) else "" for d in DIMS))


class Entry:
    def __init__(self, row):
        at = row.get("at") or {}
        num = lambda key: None if row[key] is None else int(row[key])
        self.id, self.kind, self.corrects, self.revision = row["id"], row["kind"], row["corrects"], row["revision"]
        self.effective, self.observed, self.admitted = num("effectiveMs"), num("observedMs"), num("admittedMs")
        self.evidence, self.at = row["evidence"], {d: at.get(d) or "" for d in DIMS}
        self.moves = [Move(int(m["amount"]), cell_of(at, m["unit"], m["from"]), cell_of(at, m["unit"], m["to"]), m["basis"], m.get("clears")) for m in row["moves"]]
        self.time = first(self.effective, self.observed, self.admitted)
        self.told = first(self.admitted, self.observed, self.effective)

    def key(self):
        late = float("inf")
        return (late if self.time is None else self.time, late if self.told is None else self.told, self.id)

    def credits(self):
        return sum(m.amount for m in self.moves if of(m.a).element in MONEY)

    def touches(self, wanted):
        return any(wanted(c) for m in self.moves for c in (m.a, m.b))


class Look:
    def __init__(self, book, period):
        self.book = book
        self.start, self.end, self.known = (int(period[k]) for k in ("fromMs", "toMs", "knownByMs"))
        self.stretch = max(self.end - self.start, 7 * DAY)
        after = lambda time, limit: time is not None and time > limit
        hidden = lambda e: after(e.admitted, self.known) or after(e.effective, self.end)
        self.hidden = [e for e in book.entries if hidden(e)]
        self.later = [e for e in self.hidden if after(e.effective, self.end) and e.admitted is not None and e.admitted <= self.known]
        clocked = lambda e: e.effective is not None and e.admitted is not None
        self.loose = [e for e in book.entries if not hidden(e) and not clocked(e)]
        self.all = [e for e in book.entries if not hidden(e) and clocked(e)]
        self.before = [e for e in self.all if e.effective <= self.start]
        self.during = [e for e in self.all if e.effective > self.start]
        self.ids = {e.id for e in self.all}
        self.first, self.last = collections.Counter(), collections.Counter()
        self.debit, self.credit = collections.Counter(), collections.Counter()
        for e in self.all:
            for m in e.moves:
                for cell, delta in ends(m):
                    self.last[cell] += delta
                    if e.effective <= self.start:
                        self.first[cell] += delta
                    elif delta > 0:
                        self.debit[cell] += delta
                    else:
                        self.credit[cell] -= delta

    def turn(self, cell):
        return self.debit[cell] - self.credit[cell]

    def moved(self, cell):
        return self.debit[cell] != 0 or self.credit[cell] != 0

    def posts(self, entries, wanted):
        out = []
        for e in entries:
            for m in e.moves:
                for cell, delta in ends(m):
                    if wanted(cell):
                        basis = self.book.root(m)[1].basis if m.clears and is_open(cell) else m.basis
                        out.append(Post(e, m, cell, delta, basis))
        return out

    @functools.lru_cache(None)
    def before_this(self, at):
        span = self.stretch
        if not self.all or self.start - self.all[0].effective < 3 * span:
            return None
        sums = [0, 0, 0]
        for e in self.all:
            back = self.start - e.effective
            if 0 <= back < 3 * span:
                sums[2 - back // span] += sum(natural(of(c).element, d) for m in e.moves for c, d in ends(m) if earning(c) and head(c) == at)
        return sums

    @functools.lru_cache(None)
    def this(self, at):
        return natural(CHART[at].element, sum(self.turn(c) for c in self.book.cells if earning(c) and head(c) == at))

    @functools.lru_cache(None)
    def together(self):
        heads = {}
        for c in CHART:
            if c.element == "expense":
                heads.setdefault(c.line, c.at)
        rows = [(line, self.this(at), self.before_this(at)) for line, at in heads.items()]
        if any(past is None for _, _, past in rows):
            return None
        rows = [(line, this, past) for line, this, past in rows if (this or any(past)) and not regular(past, this)]
        this, past = sum(row[1] for row in rows), [sum(row[2][i] for row in rows) for i in range(3)]
        told = lambda this, past: {"amount": str(this), "before": [str(v) for v in past]}
        return {**told(this, past), "repeats": regular(past, this), "lines": [{"line": line, **told(mine, own)} for line, mine, own in rows]}

    @functools.lru_cache(None)
    def rhythm(self, at):
        past, joint = self.before_this(at), self.together()
        if past is None:
            return "chart", CHART[at].repeats
        if CHART[at].element == "expense" and joint["repeats"] and not regular(past, self.this(at)):
            return "together", True
        return "history", regular(past, self.this(at))

    def repeats(self, at):
        return self.rhythm(at)[1]


def regular(past, this):
    return sum(1 for amount in past if amount and (not this or 10 * amount // this >= 1)) >= 2


class Book:
    def __init__(self, text):
        rows, self.repeats = {}, 0
        for line in text.splitlines():
            row = json.loads(line)
            if row["id"] in rows:
                self.repeats += 1
            rows.setdefault(row["id"], row)
        self.entity, self.source, self.epoch = (next(iter(rows.values()))[k] for k in ("entity", "source", "epoch"))
        self.entries = sorted((Entry(r) for r in rows.values()), key=Entry.key)
        self.by_id = {e.id: e for e in self.entries}
        self.cells = sorted({c for e in self.entries for m in e.moves for c in (m.a, m.b)}, key=sort_key)
        self.starts = {}
        for e in sorted(self.entries, key=lambda e: e.revision):
            self.starts[e.id] = self.starts[e.corrects] if e.corrects else e.id

    def move(self, by):
        return self.by_id[by[0]], self.by_id[by[0]].moves[by[1]]

    def root(self, m):
        name, at = m.clears.rsplit(":", 1)
        return self.move((name, int(at)))


def followed(pairs):
    sums, order = collections.Counter(), {}
    for e, amount in pairs:
        sums[e.id] += amount
        order[e.id] = e
    ids = [e.id for e in sorted(order.values(), key=Entry.key) if sums[e.id]]
    return {"count": str(len(ids)), "entries": Listed(ids, sums)}


def measured(posts, sign=1, shifts=()):
    basis = collections.Counter()
    for p in posts:
        basis[p.basis] += sign * p.delta
    for _, old, new, amount in shifts:
        basis[old] -= amount
        basis[new] += amount
    out = {"basis": {b: str(basis[b]) for b in BASES}, "evidenced": str(sum(sign * p.delta for p in posts if p.entry.proven))}
    out.update(followed((p.entry, p.delta) for p in posts))
    return out


def weak_parts(posts, sign, shifts):
    out = {}
    for basis in ("estimated", "asserted", "unexplained"):
        out[basis] = [(p.entry, sign * p.delta) for p in posts if p.basis == basis]
        out[basis] += [(e, -amount) for e, old, _, amount in shifts if old == basis] + [(e, amount) for e, _, new, amount in shifts if new == basis]
    out["no-evidence"] = [(p.entry, sign * p.delta) for p in posts if not p.entry.proven]
    return out


def netted(parts):
    sums = collections.Counter()
    for e, amount in parts:
        sums[e.id] += amount
    return {name: amount for name, amount in sums.items() if amount}


def dims(cell):
    return {d: word(getattr(cell, d)) for d in DIMS}


def digest(text):
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


def pair(then, now):
    return {"then": str(then), "now": str(now)}


def shown(table):
    return {k: str(v) if isinstance(v, int) else v for k, v in table.items()}


def believed(quotes):
    asks = [q for q in quotes if q["side"] == "ask"]
    kept, hopes = [], []
    for q in quotes:
        (hopes if q["side"] == "bid" and is_bargain_hunter(q, [a for a in asks if a["item"] == q["item"]]) else kept).append(q)
    return kept, hopes


def is_bargain_hunter(bid, asks):
    seen = [a for a in asks if 0 <= int(bid["atMs"]) - int(a["atMs"]) <= DAY]
    newest = {place: max(int(a["atMs"]) for a in seen if a["place"] == place) for place in {a["place"] for a in seen}}
    here, elsewhere = [], []
    for a in seen:
        if int(a["atMs"]) == newest[a["place"]] and int(a["price"]):
            (here if a["place"] == bid["place"] else elsewhere).extend([(int(a["price"]), int(a.get("depth") or 0))])
    left, twice_offered, wanted = int(bid.get("depth") or 0), 0, 0
    for price, depth in sorted(here) + sorted(elsewhere):
        units = min(left, depth)
        left, twice_offered, wanted = left - units, twice_offered + 2 * units * int(bid["price"]), wanted + units * price
    return twice_offered < wanted


class Close:
    def __init__(self, journal, policy):
        self.text, self.source = journal, policy
        self.book, self.p = Book(journal), json.loads(policy)
        self.p["quotes"], self.hopes = believed(self.p.get("quotes", []))
        self.now = Look(self.book, self.p["period"])
        self.then = self.again = None
        if self.p.get("prior"):
            q = self.p["prior"]
            self.then = Look(self.book, q)
            self.again = Look(self.book, {**q, "knownByMs": self.p["period"]["knownByMs"]})
        self.meets = bool(self.then) and self.then.end == self.now.start
        self.same = bool(self.then) and (self.then.start, self.then.end) == (self.now.start, self.now.end)
        limits = self.p.get("limits") or {}
        self.fresh, self.idle = (int(first(limits.get(k), usual)) for k, usual in (("freshMs", DAY), ("idleMs", 7 * DAY)))
        self.back = max(self.idle, 7 * DAY)
        self.reason = limits.get("reason")
        self.limit = int(self.p.get("materiality", "0"))
        self.wide = self.p.get("pools", "place") == "entity"
        self.kinds = {x["id"]: x["kind"] for x in self.p.get("parties", [])}
        self.chains = collections.defaultdict(list)
        for e in self.now.loose + self.now.all:
            self.chains[self.book.starts[e.id]].append(e)
        self.causes = {e.id: causes for e in self.book.entries if (causes := self.caused(e))}
        for e in self.book.entries:
            e.proven = bool(self.records(e))
        for links in map(self.own_links, list(self.chains)):
            for e in links:
                e.proven = self.proved(links) == len(links)
        for name, causes in self.causes.items():
            self.book.by_id[name].proven = all(self.book.by_id[start].proven for start in (self.book.starts[name], *causes))

    def records(self, e):
        return {proof for proof in e.evidence if proof not in self.book.by_id}

    def booked(self, start):
        return sorted((e for e in self.chains[start] if e.id in self.now.ids), key=lambda e: e.revision)

    def own_links(self, start):
        return [e for e in self.booked(start) if e.id not in self.causes]

    def caused(self, e):
        others = [self.book.by_id[name] for name in e.evidence if name in self.now.ids and self.book.starts[name] != self.book.starts[e.id]]
        named = {name for other in others for name in (other.id, *other.evidence)}
        return sorted({self.book.starts[other.id] for other in others}) if e.corrects and set(e.evidence) <= named else []

    def proved(self, links):
        left, named, last = collections.Counter(), set(), 0
        for k, e in enumerate(links):
            for m in e.moves:
                for c, d in ends(m):
                    left[c] += d
            if self.records(e) - (named if k and not any(left.values()) else set()):
                last = k + 1
            named |= self.records(e)
        return last

    def prior(self, measure):
        return pair(measure(self.then), measure(self.again)) if self.then else None

    def looks(self):
        return [look for look in (self.then, self.again) if look]

    @functools.lru_cache(None)
    def deals(self, look):
        out = collections.defaultdict(list)
        for e in look.all:
            out[self.book.starts[e.id]].append(e)
        return out

    def dealt(self, entries, kind):
        return self.dealt_in([m for e in entries for m in e.moves], kind)

    def dealt_in(self, moves, kind):
        left = collections.Counter()
        for m in moves:
            for c, d in ends(m):
                left[c] += d if earning(c) and self.dealing(c) == kind else 0
        return {c.party for c, amount in left.items() if amount}

    def friendly(self, entry, look=None):
        return bool(self.dealt(self.deals(look or self.now).get(self.book.starts[entry.id], [entry]), "related"))

    def aided(self, look):
        return -sum(d for e in look.during if self.friendly(e, look) for m in e.moves for c, d in ends(m) if earning(c))

    def dealing(self, cell):
        return self.kinds.get(cell.party, "unknown") if cell.party else "unknown" if of(cell).element == "revenue" else ""

    def line_groups(self, elements):
        groups = collections.defaultdict(list)
        for c in self.book.cells:
            if of(c).element in elements:
                groups[(head(c), c.unit)].append(c)
        return sorted(groups.items())

    def shifts(self, cells, sign):
        out = []
        for e in self.now.all:
            for m in e.moves:
                if m.clears:
                    root = self.book.root(m)[1]
                    end, signed = (root.b, m.amount) if is_open(root.a) else (root.a, -m.amount)
                    if end in cells:
                        out.append((e, root.basis, m.basis, sign * signed))
        return out

    def lines(self, elements, flows):
        now, out = self.now, []
        for (at, unit), cells in self.line_groups(elements):
            c, inside = CHART[at], set(cells)
            sign = natural(c.element, 1)
            total = (lambda look: sign * sum(look.turn(x) for x in cells)) if flows else (lambda look: sign * sum(look.last[x] for x in cells))
            posts = now.posts(now.during if flows else now.all, lambda x: x in inside)
            live = (lambda look, x: look.turn(x) != 0) if flows else (lambda look, x: look.first[x] != 0 or look.last[x] != 0)
            detail = [x for x in cells if live(now, x)]
            shifts = [] if flows else self.shifts(inside, sign)
            stats = measured(posts, sign, shifts)
            told = stats["count"] != "0" or any(netted(parts) for parts in weak_parts(posts, sign, shifts).values())
            if not told and not detail and not any(live(look, x) for look in self.looks() for x in cells):
                continue
            row = {"line": c.line, "element": c.element, "unit": unit}
            if flows:
                row["amount"] = str(total(now))
                if c.element in ("revenue", "expense"):
                    past = now.before_this(at)
                    part = lambda kind: str(sign * sum(now.turn(x) for x in cells if self.dealing(x) == kind))
                    row.update(group=GROUP[c.line], repeats=now.repeats(at), repeatsBy=now.rhythm(at)[0],
                               before=None if past is None else [str(v) for v in past], related=part("related"), unknown=part("unknown"))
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
            out.append(row if flows else {**row, "within": self.within(c.line)})
        return out

    def position(self):
        return self.lines(("asset", "liability", "equity"), False) + [self.accumulated()]

    def performance(self):
        return self.lines(("revenue", "expense"), True)

    def effort(self):
        return self.lines(("time", "operator"), True)

    def accumulated(self):
        now = self.now
        posts = now.posts(now.all, earning)
        total = lambda look: -sum(v for c, v in look.last.items() if earning(c))
        row = {"line": "result", "element": "equity", "unit": "cr", "opening": str(-sum(v for c, v in now.first.items() if earning(c))), "closing": str(total(now)),
               "gross": str(total(now)), "contra": None, "prior": self.prior(total), **measured(posts, -1), "detail": [], "within": []}
        for account in sorted({c.account for c in self.book.cells if earning(c)}):
            mine = [c for c in self.book.cells if c.account == account]
            opening, debit, credit = (sum(m[c] for c in mine) for m in (now.first, now.debit, now.credit))
            if opening or debit or credit:
                row["detail"].append({"account": account, **{d: None for d in DIMS}, "opening": str(-opening), "debits": str(debit), "credits": str(credit),
                                      "closing": str(-(opening + debit - credit)), **followed((p.entry, p.delta) for p in posts if p.cell.account == account)})
        return row

    def net(self, look):
        sums = collections.Counter()
        for c in self.book.cells:
            if earning(c):
                sums["repeatable" if look.repeats(head(c)) else "once"] -= look.turn(c)
                sums[GROUP[of(c).line]] -= look.turn(c)
        return sums

    def result(self):
        def brief(look):
            sums = self.net(look)
            net = sums["repeatable"] + sums["once"]
            deals, stays, (favors, endless) = self.aided(look), self.stays(look), self.favor(look)
            return {"repeatable": str(sums["repeatable"]), "once": str(sums["once"]), "net": str(net), "withoutFriends": None if endless else str(net - deals - stays - favors),
                    "friends": {"deals": str(deals), "stays": str(stays), "favors": str(favors)}}
        paid = collections.Counter({kind: 0 for kind in PARTIES})
        for c in self.book.cells:
            if of(c).element == "revenue":
                paid[self.dealing(c)] -= self.now.turn(c)
        return {**brief(self.now), "groups": [{"group": g, "amount": str(self.net(self.now)[g])} for g in GROUPS], "paidBy": {kind: str(paid[kind]) for kind in PARTIES}, "together": self.now.together(),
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
        key = lambda f: (ORDER.index(of(f[2]).activity), head(f[2]))
        sides = lambda flows: {"amount": str(sum(f[3] for f in flows)), "in": str(sum(f[3] for f in flows if f[5])), "out": str(-sum(f[3] for f in flows if not f[5]))}
        flows = {look: self.flows(look) for look in [self.now] + self.looks()}
        out = []
        for k in sorted({key(f) for part in flows.values() for f in part}):
            mine = [f for f in flows[self.now] if key(f) == k]
            sums = sides(mine)
            prior = self.prior(lambda look: sum(f[3] for f in flows[look] if key(f) == k))
            if sums["in"] == sums["out"] == "0" and prior in (None, pair(0, 0)):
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

    def lowest(self, cells):
        now = self.now
        level = sum(now.first[c] for c in cells)
        low, at = level, now.start
        for time, moment in itertools.groupby(now.during, key=lambda e: e.effective):
            level += sum(d for e in moment for m in e.moves for c, d in ends(m) if c in cells)
            if level < low:
                low, at = level, time
        return {"amount": str(low), "atMs": str(at)}

    def liquidity(self):
        own = [c for c in self.book.cells if is_cash(c)]

        def figures(look):
            flows = self.flows(look)
            out = {"opening": sum(look.first[c] for c in own)}
            out.update({a: sum(f[3] for f in flows if of(f[2]).activity == a) for a in ORDER})
            out["closing"] = sum(look.last[c] for c in own)
            out["free"] = sum(look.last[c] for c in own if of(c).line == "cash")
            out["restricted"] = sum(look.last[c] for c in own if of(c).line == "restricted")
            return shown(out)
        return {**figures(self.now), "lowest": self.lowest({c for c in own if of(c).line == "cash"}),
                "prior": {"then": figures(self.then), "now": figures(self.again)} if self.then else None}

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
                            "lowest": self.lowest({c}), **self.brief(("cr", c.place, c.lot, not free)),
                            **followed((p.entry, p.delta) for p in now.posts(now.all, lambda x: x == c))})
        return out

    def equity(self):
        now, out = self.now, []
        parts = ("brought-in", "contributed", "distributed", "result", "unidentified")
        part = lambda c: "result" if earning(c) else {"opening": "brought-in"}.get(of(c).line, of(c).line)
        inside = lambda c: earning(c) or of(c).element == "equity"
        opening = now.posts(now.before, inside)
        known = lambda p: not self.meets or p.entry.id in self.then.ids
        late = [p for p in opening if not known(p)]
        rows = [("opening", [p for p in opening if known(p)], lambda look: -sum(v for c, v in look.first.items() if inside(c))),
                ("corrections", [p for p in late if p.entry.kind != "method"], None), ("change-of-rules", [p for p in late if p.entry.kind == "method"], None)]
        for name in parts:
            rows.append((name, [p for p in now.posts(now.during, inside) if part(p.cell) == name],
                         lambda look, name=name: -sum(look.turn(c) for c in self.book.cells if inside(c) and part(c) == name)))
        rows.append(("closing", now.posts(now.all, inside), lambda look: -sum(v for c, v in look.last.items() if inside(c))))
        for name, posts, measure in rows:
            amount = None if measure is None and not self.meets else str(-sum(p.delta for p in posts))
            out.append({"line": name, "amount": amount, "prior": self.prior(measure) if measure else None, **measured(posts, -1)})
        return out

    @functools.lru_cache(None)
    def on_record(self, anytime):
        known = self.book.entries if anytime else [*self.now.loose, *self.now.all, *self.now.later]
        return {self.book.starts[e.id] for e in known if any(proof not in self.book.by_id for proof in e.evidence)}

    def recorded(self, e, anytime=False):
        return self.book.starts[e.id] in self.on_record(anytime)

    def tells(self, e, marks, anytime=False):
        read = any(c in marks and of(c).code == "memo:counted" for m in e.moves if m.basis != "asserted" for c in (m.a, m.b))
        return read and self.recorded(e, anytime)

    def fails(self, e, marks):
        counted = any(c in marks and of(c).code == "memo:counted" for m in e.moves for c in (m.a, m.b))
        said = counted and not self.recorded(e) or any(c in marks and of(c).code == "memo:counted" for m in e.moves if m.basis == "asserted" for c in (m.a, m.b))
        return said or any(m.b in marks and of(m.b).code == "memo:unknown" for m in e.moves)

    @functools.lru_cache(None)
    def spots(self):
        kept = collections.defaultdict(lambda: ([], []))
        for c in self.book.cells:
            if is_cash(c) or of(c).element == "held" and real(c):
                kept[c.unit, c.place, c.lot, {"asset:cash": FREE, "held:free": FREE, "held:service": SERVES}.get(of(c).code, ASIDE)][0].append(c)
        plain = set(kept)
        for c in self.book.cells:
            if of(c).code in ("memo:counted", "memo:unknown"):
                unit = c.unit if c.unit != "count" else f"item:{c.item}" if c.item else "cr"
                homes = [(unit, c.place, c.lot, state) for state in (FREE, SERVES)]
                kept[next((home for home in homes if home in plain), (unit, c.place, c.lot, ASIDE if c.lot else FREE))][1].append(c)
        return dict(sorted(kept.items()))

    @functools.lru_cache(None)
    def looked(self, key):
        now, (cells, marks) = self.now, self.spots()[key]
        line = sorted(now.all + now.later, key=Entry.key)
        tells = lambda e: self.tells(e, marks)
        level = lambda upto, wanted: sum(d for e in line if e.effective <= upto for m in e.moves for c, d in ends(m) if c in wanted)
        strange = lambda c: of(c).code in ("in:found", "out:missing", "equity:unidentified")
        said = [c for c in marks if of(c).code == "memo:counted" and c.unit != "count"]
        out = []
        for time in sorted({e.effective for e in line if tells(e)}):
            settled = lambda start: sum(d for e in line if start < e.effective <= time for m in e.moves for (c, d), other in zip(ends(m), (m.b, m.a))
                                        if c in cells and (tells(e) or strange(other)))
            books, alone = level(time, cells), settled(time - 1)
            out.append((Count([e for e in line if e.effective == time and tells(e)][-1], time, level(time, said), books - (settled(now.end) if time > now.end else alone), books), books - alone))
        return out

    @functools.lru_cache(None)
    def count_of(self, key):
        now, (cells, marks) = self.now, self.spots()[key]
        counts = [count for count, _ in self.looked(key)]
        before = next((c for c in reversed(counts) if c.time <= now.end), None)
        after = next((c for c in counts if c.time > now.end), None)
        last = min((c for c in (before, after) if c), key=lambda c: abs(c.time - now.end), default=None)
        late = next((e for e in reversed(now.hidden) if e.effective is not None and e.effective <= now.end and self.tells(e, marks, True)), None)
        failed = next((e for e in reversed(now.all) if self.fails(e, marks)), None)
        turned = lambda entries: [d for e in entries for m in e.moves for c, d in ends(m) if c in cells]
        if last and last.time > now.end:
            more = -sum(min(d, 0) for d in turned(e for e in now.later if e.effective <= last.time))
        else:
            more = sum(max(d, 0) for d in turned(e for e in now.all if last is None or e.effective > last.time))
        return last, late, failed, sum(now.last[c] for c in cells), more

    @functools.lru_cache(None)
    def strays(self):
        return {count.entry.id for key in self.spots() for count, books in self.looked(key) if count.time > self.now.end and count.seen != books}

    def state(self, key):
        last, late, failed, closing, gained = self.count_of(key)
        if last is None:
            return "late" if late else "missing"
        if last.seen != last.after:
            return "open"
        if abs(self.now.end - last.time) > self.fresh:
            return "late" if late else "stale"
        return "agrees" if last.seen == last.before else "differs"

    def reported(self):
        return [key for key in self.spots() if any(self.count_of(key)[:3]) or key[3] != ASIDE and self.count_of(key)[3]]

    def counted_since(self, c, time):
        if not (is_cash(c) or of(c).element == "held" and real(c)):
            return False
        last = next((self.count_of(key)[0] for key, (cells, _) in self.spots().items() if c in cells), None)
        return last is not None and last.time >= time

    def counted_early(self, c, time, limit):
        key = next((key for key, (cells, _) in self.spots().items() if c in cells), None)
        return any(time <= count.time <= limit and count.seen >= count.before for count, _ in self.looked(key))

    def brief(self, key):
        last = self.count_of(key)[0] if key in self.spots() else None
        if last is None:
            return {"counted": None, "countedMs": None, "difference": None}
        return {"counted": str(last.seen), "countedMs": str(last.time), "difference": str(last.seen - last.before)}

    def counts(self):
        out = []
        for key in self.reported():
            unit, place, lot, tied = key
            last, late, failed, closing, _ = self.count_of(key)
            told = last.entry if last else late or failed
            out.append({"unit": unit, "place": word(place), "lot": word(lot), "kept": ("free", "set-aside", "in-service")[tied], "books": str(closing), **self.brief(key),
                        "ageMs": str(abs(self.now.end - last.time)) if last else None, "unbooked": str(last.seen - last.after) if last else None,
                        "since": str(closing - last.after) if last else None, "state": self.state(key), "entries": [told.id] if told else []})
        return out

    def usage(self, item, place):
        uses = {}
        for u in self.p.get("uses", []):
            uses.setdefault((u["item"], u.get("place") or ""), u["designation"])
        return first(uses.get((item, place)), uses.get((item, "")))

    @functools.lru_cache(None)
    def piles(self):
        out = {}
        for c in self.book.cells:
            if of(c).element in ("held", "in", "out") and good(c.unit):
                out.setdefault((good(c.unit)[0], c.place), []).append(c)
            elif of(c).line == "stock" or of(c).code in ("revenue:goods", "expense:goods"):
                out.setdefault((c.item, c.place), []).append(c)
        return dict(sorted(out.items()))

    @functools.lru_cache(None)
    def marked(self, name):
        return name in self.sent_back or any(of(c).element in ("held", "in", "out") and good(c.unit) == (name, True) for c in self.book.cells)

    @functools.cached_property
    def sent_back(self):
        moves = (m for e in self.now.all if not e.corrects for m in e.moves)
        return {good(m.a.unit)[0] for m in moves if of(m.a).element == "held" and of(m.b).element == "in" and good(m.a.unit)}

    def unsupported(self, e, ways=LEAVES):
        priced = {c.item for m in e.moves for c in (m.a, m.b) if of(c).line in ("stock", "plant")}
        for i, m in enumerate(e.moves):
            for cell, units in ends(m):
                name, blank = good(cell.unit) or (None, False)
                if name is not None and of(cell).code in ways and (blank if self.marked(name) else name not in priced):
                    yield i, cell, units

    def stocked(self, cells):
        return sum(self.now.last[c] for c in cells if on_shelf(c))

    def stocked_at(self, look, cells):
        return sum(look.last[c] for c in cells if real(c) and of(c).code not in ("held:service", "held:job"))

    @functools.lru_cache(None)
    def costed_lots(self, look):
        return {(item, c.lot) for (item, _), cells in self.piles().items() for c in cells if c.lot and of(c).line == "stock" and look.last[c]}

    def pool_of(self, look, item, place, lot):
        return (item, "", lot) if (item, lot) in self.costed_lots(look) else (item, "" if self.wide else place, "")

    @functools.lru_cache(None)
    def pooled(self, look):
        out = collections.defaultdict(lambda: [0, 0])
        for (item, place), cells in self.piles().items():
            for c in cells:
                if of(c).line == "stock":
                    out[self.pool_of(look, item, place, c.lot)][0] += look.last[c]
                elif on_shelf(c):
                    out[self.pool_of(look, item, place, c.lot)][1] += look.last[c]
        return out

    @functools.lru_cache(None)
    def set_aside(self, look):
        out, taken, paid = {}, collections.Counter(), collections.Counter()
        for c in sorted((c for c in self.book.cells if on_shelf(c) and of(c).code != "held:free" and look.last[c] > 0), key=sort_key):
            pool = self.pool_of(look, good(c.unit)[0], c.place, c.lot)
            if not pool[2]:
                taken[pool] += look.last[c]
                cost, units = self.pooled(look)[pool]
                out[c] = share(cost, taken[pool], units) - paid[pool]
                paid[pool] += out[c]
        return out

    def cost_of(self, name, place, lot, units):
        cost, whole = self.pooled(self.now)[self.pool_of(self.now, name, place, lot)]
        return share(cost, units, whole)

    def figures(self, look, item, cells):
        held = [c for c in cells if of(c).element == "held"]
        total = lambda wanted: sum(look.last[c] for c in wanted)
        turn = lambda code: sum(look.turn(c) for c in cells if of(c).code == code and (code != "out:sold" or real(c)))
        stock = [c for c in cells if of(c).line == "stock"]
        out = {"closing": total(c for c in held if real(c)), "service": total(c for c in held if real(c) and of(c).code == "held:service"),
               "aside": {"units": str(total(c for c in held if real(c) and of(c).code not in ("held:service", "held:free"))), "cost": str(total(c for c in stock if c.lot) + sum(cost for c, cost in self.set_aside(look).items() if c in cells))},
               "cost": total(stock), "sold": turn("out:sold"), "earned": -turn("revenue:goods"), "released": turn("expense:goods")}
        if self.marked(item):
            out["unpriced"] = total(c for c in held if not real(c))
        else:
            cost = sum(look.last[c] for (name, _), own in self.piles().items() if name == item for c in own if of(c).line == "stock") if self.wide else out["cost"]
            out["unpriced"] = 0 if cost else max(self.stocked_at(look, held), 0)
        return out

    def roll(self, cells):
        now, held = self.now, [c for c in cells if of(c).element == "held"]
        ways = {side: {k.code.split(":")[1]: natural(side, sum(now.turn(c) for c in cells if of(c) == k)) for k in CHART if k.element == side} for side in ("in", "out")}
        opening, closing = sum(now.first[c] for c in held), sum(now.last[c] for c in held)
        return opening, ways, closing - opening - sum(ways["in"].values()) + sum(ways["out"].values()), closing

    def resources(self):
        now, out = self.now, []
        lost = collections.Counter()
        for e in now.during:
            for _, cell, units in self.unsupported(e):
                lost[(good(cell.unit)[0], cell.place)] += units
        for (item, place), cells in self.piles().items():
            units = [c for c in cells if of(c).element in ("held", "in", "out") and real(c)]
            shelf, stock = [c for c in units if of(c).element == "held"], [c for c in cells if of(c).line == "stock"]
            total = lambda table, wanted: sum(table[c] for c in wanted)
            opening, ways, moved, closing = self.roll(units)
            blanks = self.roll([c for c in cells if of(c).element in ("held", "in", "out") and not real(c)])
            is_stock = lambda c: of(c).line == "stock"
            other = lambda end, own: not is_stock(end) or end.item != own.item
            value = {"opening": total(now.first, stock), "added": sum(m.amount for e in now.during for m in e.moves if m.b in stock and other(m.a, m.b)),
                     "released": sum(m.amount for e in now.during for m in e.moves if m.a in stock and other(m.b, m.a)), "closing": total(now.last, stock)}
            value["moved"] = value["closing"] - value["opening"] - value["added"] + value["released"]
            f = self.figures(now, item, cells)
            prior = {"then": shown(self.figures(self.then, item, cells)), "now": shown(self.figures(self.again, item, cells))} if self.then else None
            numbers = lambda table: [v for v in table.values() if not isinstance(v, dict)] + list(table["aside"].values())
            flat = lambda first, ways, moved, last: (first, last, moved, *ways["in"].values(), *ways["out"].values())
            states = {k.code.split(":")[1]: sum(now.last[c] for c in shelf if of(c) == k) for k in CHART if k.element == "held"}
            quiet = not any((*states.values(), *flat(opening, ways, moved, closing), *flat(*blanks), *value.values(), *(int(v) for v in numbers(f))))
            if quiet and not (prior and any(int(v) for side in prior.values() for v in numbers(side))):
                continue
            out.append({"item": word(item), "place": word(place), "use": self.usage(item, place), "opening": str(opening), "in": shown(ways["in"]), "out": shown(ways["out"]),
                        "moved": str(moved), "closing": str(closing),
                        "states": shown(states),
                        "lowest": self.lowest(set(shelf)), **self.brief((f"item:{item}", place, "", False)), "aside": f["aside"], "cost": str(value["closing"]), "value": shown(value),
                        "earned": str(f["earned"]), "released": str(f["released"]), "unpriced": str(f["unpriced"]), "unpricedOut": str(lost[(item, place)]), "prior": prior,
                        **measured(now.posts(now.all, lambda c: c in shelf))})
        return out

    def custody(self):
        now, out = self.now, []
        for c in self.book.cells:
            if of(c).code == "held:custody" and (now.first[c] or now.moved(c)):
                out.append({"item": good(c.unit)[0], "place": word(c.place), "lot": word(c.lot), "party": word(c.party), "opening": str(now.first[c]),
                            "received": str(now.debit[c]), "returned": str(now.credit[c]), "closing": str(now.last[c]),
                            **followed((p.entry, p.delta) for p in now.posts(now.all, lambda x: x == c))})
        return out

    def quotes(self, side):
        known = [q for q in self.p.get("quotes", []) if q["side"] == side and int(q["atMs"]) <= self.now.known]
        nearest = lambda q: min((int(x["atMs"]) for x in known if (x["item"], x["place"]) == (q["item"], q["place"])), key=lambda at: (abs(at - self.now.end), at))
        way = -1 if side == "bid" else 1
        return sorted((q for q in known if int(q["atMs"]) == nearest(q)), key=lambda q: (way * int(q["price"]), q["place"], -1 if q.get("depth") is None else int(q["depth"])))

    def depth(self, q):
        return 0 if abs(self.now.end - int(q["atMs"])) > self.fresh else int(q.get("depth") or 0)

    @functools.lru_cache(None)
    def scope(self, item, place):
        named = {(u["item"], u.get("place") or "") for u in self.p.get("uses", [])}
        return None if not item or self.usage(item, place) != "supply" else (item, place if (item, place) in named else "")

    @functools.lru_cache(None)
    def depots(self):
        shelved = lambda c: of(c).element == "held" and real(c) and of(c).code not in ("held:service", "held:job")
        home = lambda c: self.scope(good(c.unit)[0], c.place)
        out = {}
        for (item, place), cells in self.piles().items():
            if self.scope(item, place):
                d = out.setdefault(self.scope(item, place), collections.Counter())
                d["units"] += self.stocked(cells)
                d["cost"] += sum(self.now.last[c] for c in cells if of(c).line == "stock")
        for c in self.book.cells:
            if is_product(c) and self.now.last[c] and self.scope(good(c.unit)[0], c.place):
                out.setdefault(self.scope(good(c.unit)[0], c.place), collections.Counter())
        sent, eaten = collections.Counter(), collections.Counter()
        for e in self.now.all:
            if e.effective <= self.now.end - 3 * self.now.stretch:
                continue
            for m in e.moves:
                for a, b, units in ((m.a, m.b, m.amount), (m.b, m.a, -m.amount)):
                    into = of(b).code in ("out:used", "out:spent", "held:service", "held:job")
                    if shelved(a) and into:
                        eaten[good(a.unit)[0]] += units
                    if not shelved(a) or not home(a):
                        continue
                    if into:
                        out[home(a)]["used"] += units
                    elif shelved(b) and home(b) != home(a):
                        sent[(home(a), b.place)] += units
        for (key, _), units in sent.items():
            out[key]["used"] += max(units, 0)
        for (item, _), d in out.items():
            d["used"] = min(d["used"], eaten[item])
        return out

    def supplies(self, item, cost):
        rows, all_units, before, names = [], sum(d["units"] for (name, _), d in self.depots().items() if name == item), 0, [name for name, _ in self.depots()]
        for (name, place), d in sorted(self.depots().items()):
            if name == item:
                before += d["units"]
                whole = (cost if len(rows) == names.count(item) - 1 else share(cost, before, all_units)) - sum(int(row["cost"]) for row in rows) if self.wide else d["cost"]
                bare = max(d["units"] - max(d["used"], 0), 0)
                rows.append({"place": place or None, "units": str(d["units"]), "cost": str(whole), "used": str(d["used"]), "untested": str(bare),
                             "untestedCost": str(whole - share(whole, d["units"] - bare, d["units"]) if bare else 0)})
        return rows

    @functools.lru_cache(None)
    def worths(self):
        items = {}
        fresh = lambda: collections.Counter(bids=[], asks=[], used=[])
        for (item, place), cells in self.piles().items():
            if not item:
                continue
            w = items.setdefault(item, fresh())
            w["units"] += self.stocked(cells)
            w["cost"] += sum(self.now.last[c] for c in cells if of(c).line == "stock")
            w["free"] += sum(self.now.last[c] for c in cells if of(c).code == "held:free" and real(c))
        for item in {p["item"] for p in self.offered()} | {item for item, _ in self.depots()}:
            items.setdefault(item, fresh())
        for side in ("bid", "ask"):
            for q in self.quotes(side):
                items.setdefault(q["item"], fresh())[side + "s"].append(q)
        for item, w in items.items():
            w["bids"] = sorted(w["bids"], key=lambda q: (-self.kept_of(q), q["place"], -int(q["price"])))
            loose = {place: sum(self.now.last[c] for c in cells if of(c).code == "held:free" and real(c)) for (name, place), cells in self.piles().items() if name == item}
            w["used"] = [n for _, n in self.fill([[q, self.depth(q)] for q in w["bids"]], max(w["free"], 0))]
            w["loose"] = self.brings(zip(w["bids"], w["used"]), loose)
            w["pools"], w["left"] = self.pools(item, w["units"], w["cost"]), [[q, self.depth(q)] for q in w["bids"]]
            for p in w["pools"]:
                self.test(p, w["left"])
            for line, name in (("stock", "sale"), ("plant", "offer")):
                w[name], w[name + "_cost"] = (sum(p[k] for p in w["pools"] if p["line"] == line) for k in ("units", "cost"))
            w["sold"] = {k: sum(p["sold"][k] for p in w["pools"]) for k in ("units", "charges", "travels", "brings")}
            w["supply"] = self.supplies(item, w["cost"] - w["sale_cost"])
            w["most"] = w["loose"]["most"] or any(p["sold"]["most"] for p in w["pools"])
            w["untested"] = sum(p["bare"] for p in w["pools"]) + sum(int(d["untested"]) for d in w["supply"])
            w["blind"] = sum(p["blind"] for p in w["pools"]) + sum(int(d["untestedCost"]) for d in w["supply"])
            known = [p["loss"] for p in w["pools"] if p["loss"] is not None]
            w["impairment"] = sum(known) if known else None
        return dict(sorted(items.items()))

    def pools(self, item, units, cost):
        late = collections.Counter({o.cell: o.late if of(o.cell).line == "stock" else o.gone for o in self.opens() if o.kind == "tied-up"})
        shelves = [(place, [c for c in cells if of(c).line == "stock" or of(c).element == "held"]) for (name, place), cells in self.piles().items() if name == item]
        lost, waits = (lambda cells: -sum(self.now.last[c] for c in cells if of(c).contra)), (lambda cells: sum(late[c] for c in cells))
        paid = lambda cells: sum(self.now.last[c] for c in cells if of(c).line == "stock")
        sale = [(place, cells) for place, cells in shelves if self.usage(item, place) != "supply" and any(self.now.last[c] for c in cells)]
        if self.wide:
            sale = [(place, cells) for place, cells in sale if self.stocked(cells) or paid(cells)]
            whole, lies = [c for _, cells in shelves for c in cells], {place: self.stocked(cells) for place, cells in sale}
            mine = sum(lies.values())
            part = lambda amount: amount if mine == units else share(amount, mine, units)
            found = [{"line": "stock", "place": "", "lot": "", "units": mine, "cost": part(cost), "written": part(lost(whole)), "late": max(0, min(part(waits(whole)), part(cost))), "lies": lies}] if sale else []
        else:
            found = []
            for place, cells in sale:
                stands = {c: self.pool_of(self.now, item, place, c.lot)[2] for c in cells}
                for lot in sorted(set(stands.values())):
                    own = [c for c in cells if stands[c] == lot]
                    found.append({"line": "stock", "place": place, "lot": lot, "units": self.stocked(own), "cost": paid(own), "written": lost(own),
                                  "late": waits(own), "lies": {place: self.stocked(own)}})
        found += [dict(p) for p in self.offered() if p["item"] == item]
        dear = lambda p: (p["units"] <= 0, -fractions.Fraction(p["cost"] + p["written"], p["units"]) if p["units"] > 0 else 0, p["place"], p["lot"], p["line"] == "plant")
        return sorted((p for p in found if p["units"] or p["cost"]), key=dear)

    @functools.lru_cache(None)
    def plant_written(self):
        holds, lost = collections.Counter(), collections.Counter()
        for m in (m for e in self.now.all for m in e.moves):
            a, b = (berth(c) if is_equipment(c) else None for c in (m.a, m.b))
            gone = 0
            if a == b:
                continue
            if a:
                if is_write_off(m.b):
                    lost[a] += m.amount
                else:
                    gone = lost[a] if m.amount >= holds[a] else share(lost[a], m.amount, holds[a])
                    lost[a] -= gone
                holds[a] -= m.amount
            if b:
                lost[b] = max(0, lost[b] - m.amount) if is_write_off(m.a) else lost[b] + gone
                holds[b] += m.amount
        return lost

    @functools.lru_cache(None)
    def offered(self):
        out, told = {}, set()
        for c in sorted((c for c in self.book.cells if is_equipment(c) or of(c).code == "held:service" and real(c)), key=sort_key):
            home, amount = berth(c), self.now.last[c]
            if not amount or self.usage(home[0], c.place) != "sale":
                continue
            p = out.setdefault((home[0], c.place, c.lot), {"line": "plant", "item": home[0], "place": c.place, "lot": c.lot, "units": 0, "cost": 0, "written": 0, "late": 0, "lies": {c.place: 0}})
            if of(c).line == "plant":
                p["cost"] += amount
                p["written"] += self.plant_written()[home] if home not in told else 0
                told.add(home)
            else:
                p["units"] += amount
                p["lies"] = {c.place: p["units"]}
        return list(out.values())

    def test(self, p, bids):
        p["sold"] = self.brings(self.fill(bids, max(p["units"], 0)), p["lies"])
        covered, before = p["sold"]["units"], p["cost"] + p["written"]
        met = share(before, covered, p["units"])
        p["bare"] = max(p["units"] - covered, 0)
        p["blind"] = min(p["cost"], before - met) if p["bare"] else 0
        p["loss"] = max(0, met - p["sold"]["brings"] - p["written"] - p["late"]) if covered > 0 and p["cost"] >= 0 else None

    def fill(self, levels, wanted):
        out = []
        for level in levels:
            part = min(level[1], wanted)
            level[1] -= part
            wanted -= part
            out.append((level[0], part))
        return out

    def kept_of(self, q):
        rate = self.tariffs().get(q["place"])
        return int(q["price"]) * (1 - fractions.Fraction(rate["paid"], rate["sold"]) if rate else 1)

    def left_of(self, q):
        rate = self.tariffs().get(q["place"])
        return int(q["price"]) - (share(int(q["price"]), rate["paid"], rate["sold"]) if rate else 0)

    def brings(self, taken, lies):
        units, price = collections.Counter(), collections.Counter()
        for q, n in taken:
            units[q["place"]] += n
            price[q["place"]] += n * int(q["price"])
        met = [place for place in units if units[place]]
        rate = self.tariffs().get
        less = {place: share(price[place], rate(place)["paid"], rate(place)["sold"]) if rate(place) else 0 for place in met}
        away = sum(max(0, units[place] - max(0, lies.get(place, 0))) for place in met)
        return {"units": sum(units.values()), "charges": sum(less.values()), "travels": away, "brings": sum(price[place] - less[place] for place in met),
                "most": away > 0 or any(rate(place) is None for place in met)}

    @functools.lru_cache(None)
    def tariffs(self):
        out, read, starts = {}, set(), self.book.starts
        for e in reversed(self.now.all):
            if starts[e.id] in read or not e.touches(lambda c: of(c).code == "revenue:goods"):
                continue
            read.add(starts[e.id])
            sold, paid, trail = collections.Counter(), collections.Counter(), []
            for x in self.now.all:
                for c, delta in ((c, d) for m in x.moves for c, d in ends(m) if starts[x.id] == starts[e.id]):
                    if of(c).code == "revenue:goods":
                        sold[c.place] -= delta
                    elif of(c).code in ("expense:fee", "expense:tax"):
                        paid[of(c).code] += delta
                    else:
                        continue
                    trail.append((x, abs(delta)))
            whole = sum(sold.values())
            for place in sold:
                if whole > 0 and sold[place] > 0 and place not in out:
                    out[place] = {"at": e.effective, "sold": whole, "fee": paid["expense:fee"], "tax": paid["expense:tax"], "paid": min(max(sum(paid.values()), 0), whole), "trail": trail}
        return {place: out[place] for place in sorted({q["place"] for q in self.quotes("bid")}) if place in out}

    def rates(self):
        return [{"place": place, "atMs": str(r["at"]), **{k: str(r[k]) for k in ("sold", "fee", "tax")}, **followed(r["trail"])} for place, r in self.tariffs().items()]

    @functools.lru_cache(None)
    def works(self):
        now, out = self.now, []
        left, self.made = {scope: max(0, max(0, d["used"]) - max(0, d["units"])) for scope, d in self.depots().items()}, collections.defaultdict(lambda: [0, 0])
        roles = {c: "cost" if of(c).code == "asset:wip" else "owed" if of(c).code == "memo:committed" and c.unit == "cr" else "product" if is_product(c)
                 else "aside" if of(c).line == "stock" and c.lot else None for c in self.book.cells}
        purposes = {}
        for c in self.book.cells:
            if is_contract(c) and c.purpose:
                purposes[c.lot] = min(purposes.get(c.lot, c.purpose), c.purpose)
        for lot in sorted({c.lot for c, role in roles.items() if role in ("cost", "product") and now.last[c]}):
            mine = {role: [c for c in sorted(self.book.cells, key=sort_key) if roles[c] == role and c.lot == lot and now.last[c]] for role in ("cost", "aside", "owed", "product")}
            cost, aside, owed = (sum(now.last[c] for c in mine[role]) for role in ("cost", "aside", "owed"))
            aside += sum(cost for c, cost in self.set_aside(now).items() if lot and c.lot == lot)
            stands = {c.place for c in mine["cost"] or mine["product"]}
            wares = {}
            for c in mine["product"]:
                key = (good(c.unit)[0], c.place)
                wares[key] = wares.get(key, 0) + now.last[c]
            products = []
            for (item, place), units in wares.items():
                book = self.worths().get(item, {"left": []})["left"] if self.usage(item, place) != "supply" and units > 0 else []
                products.append({"item": item, "place": place, "units": units, "scope": self.scope(item, place), **{f"sold-{k}": v for k, v in self.brings(self.fill(book, units), {place: units}).items()}})
            for p in (p for p in products if p["scope"] and p["units"] > 0):
                p["sold-units"] = min(p["units"], left[p["scope"]])
                left[p["scope"]] -= p["sold-units"]
                self.made[p["scope"]] = [a + b for a, b in zip(self.made[p["scope"]], (p["units"], p["units"] - p["sold-units"]))]
            keeps = any(p["scope"] for p in products)
            sure = bool(products) and not keeps and all(p["sold-units"] > 0 for p in products)
            worth = sum((2 * p["sold-brings"] * p["units"] + p["sold-units"]) // (2 * p["sold-units"]) for p in products) if sure else None
            written = self.written_off(lot)
            short = max(0, min(cost + written, cost + written + aside + owed - worth)) if sure else None
            covered = 0 if worth is None else share(cost + written, sum(p["sold-brings"] for p in products), worth) if worth else cost + written
            open_part = lambda p: fractions.Fraction(p["units"] - p["sold-units"], p["units"]) if p["units"] > 0 else 1
            least = max(products, key=open_part) if keeps else None
            blind = None if not products else max(0, min(cost, cost + written - covered)) if not keeps else max(0, cost - share(cost, least["sold-units"], least["units"]))
            late = sum(o.late for o in self.opens() if o.kind == "tied-up" and roles[o.cell] == "cost" and o.cell.lot == lot)
            loss = None if short is None else max(0, (share(short, sum(p["sold-brings"] for p in products), worth) if worth else short) - written - late)
            trail = [(e, abs(d)) for e in now.all for m in e.moves for c, d in ends(m) if roles[c] and c.lot == lot]
            out.append({"lot": lot, "place": stands.pop() if len(stands) == 1 else "", "purpose": purposes.get(lot, ""), "cost": cost, "written": written, "late": late, "aside": aside, "owed": owed, "products": products,
                        "worth": worth, "blind": blind, "least": least, "loss": loss, "most": any(p["sold-most"] for p in products), "trail": trail})
        return out

    def written_off(self, lot):
        holds = lost = 0
        inside = lambda c: of(c).code == "asset:wip" and c.lot == lot
        for m in (m for e in self.now.all for m in e.moves if inside(m.a) != inside(m.b)):
            into, other = (m.amount, m.a) if inside(m.b) else (-m.amount, m.b)
            if of(other).code == "expense:impairment":
                lost = max(0, lost - into)
            elif into < 0:
                lost -= lost if -into >= holds else share(lost, -into, holds)
            holds += into
        return lost

    def jobs(self):
        ware = lambda p: {"item": p["item"], "place": word(p["place"]), "units": str(p["units"]), "use": self.usage(p["item"], p["place"]), "covered": str(p["sold-units"]),
                          **{k: str(p[f"sold-{k}"]) for k in ("charges", "travels", "brings")}}
        return [{"lot": word(j["lot"]), "place": word(j["place"]), "purpose": word(j["purpose"]), "cost": str(j["cost"]), "written": str(j["written"]), "pastAmount": str(j["late"]), "aside": str(j["aside"]), "toPay": str(j["owed"]),
                 "products": [ware(p) for p in j["products"]], "worth": big(j["worth"]), "untestedCost": big(j["blind"]), "impairment": big(j["loss"]), "atMost": j["most"], **followed(j["trail"])} for j in self.works()]

    def values(self):
        self.works()
        def offer(q, *used):
            age = abs(self.now.end - int(q["atMs"]))
            more = {"net": str(self.left_of(q)), "used": str(used[0])} if used else {}
            return {"place": q["place"], "price": q["price"], "depth": q.get("depth"), **more, "atMs": q["atMs"], "ageMs": str(age), "stale": age > self.fresh}
        sold = lambda s: {"covered": str(s["units"]), **{k: str(s[k]) for k in ("charges", "travels", "brings")}}
        pool = lambda p: {"line": p["line"], "place": word(p["place"]), "lot": word(p["lot"]), "units": str(p["units"]), "cost": str(p["cost"]), "written": str(p["written"]), "pastAmount": str(p["late"]), **sold(p["sold"]),
                          "untested": str(p["bare"]), "untestedCost": str(p["blind"]), "impairment": big(p["loss"]), "atMost": p["sold"]["most"]}
        return [{"item": item, "units": str(w["units"]), "free": str(w["free"]), "cost": str(w["cost"]), "reachable": str(w["loose"]["units"]), "proceeds": str(w["loose"]["brings"]),
                 "unmatched": str(w["free"] - w["loose"]["units"]), "forSale": str(w["sale"]), "forSaleCost": str(w["sale_cost"]), "offered": str(w["offer"]), "offeredCost": str(w["offer_cost"]), **sold(w["sold"]), "pools": [pool(p) for p in w["pools"]], "atMost": w["most"],
                 "forUse": str(w["units"] - w["sale"]), "forUseCost": str(w["cost"] - w["sale_cost"]),
                 "supply": [{**row, **dict(zip(("making", "makingUntested"), map(str, self.made[item, row["place"] or ""])))} for row in w["supply"]],
                 "untested": str(w["untested"]), "untestedCost": str(w["blind"]), "impairment": big(w["impairment"]), "bids": [offer(q, u) for q, u in zip(w["bids"], w["used"])],
                 "asks": [offer(q) for q in w["asks"]]} for item, w in self.worths().items() if w["bids"] or w["asks"] or w["untested"] or any(self.made[item, row["place"] or ""][0] for row in w["supply"])]

    def listed(self, axis):
        return self.p.get({"purpose": "purposes", "place": "places", "party": "parties"}[axis], [])

    @functools.lru_cache(None)
    def tree(self, axis):
        rows = [(x["id"], x.get("parent")) for x in self.listed(axis)]
        parents = dict(rows)
        for _, up in rows:
            if up:
                parents.setdefault(up, None)
        for name in sorted({getattr(c, axis) for c in self.book.cells} | {e.at["purpose"] for e in self.book.entries if axis == "purpose"} - {""}):
            if not name:
                continue
            parents.setdefault(name, None)
        return parents

    @functools.lru_cache(None)
    def up(self, axis, name):
        parents, out = self.tree(axis), []
        while name and name in parents:
            out.append(name)
            name = parents[name]
        return out or [None]

    def parts(self, axis):
        now = self.now
        rows = {x["id"]: x for x in self.listed(axis)}
        for name in [*self.tree(axis), None]:
            under = [c for c in self.book.cells if name in self.up(axis, getattr(c, axis))]
            own = [c for c in under if (getattr(c, axis) or None) == name]
            side = lambda cells, element: natural(element, sum(now.turn(c) for c in cells if of(c).element == element))
            came, lost = self.carried_over(now, name) if axis == "purpose" else (0, 0)
            yield {"id": name, "known": rows.get(name), "under": under, "own": own, "revenue": side(under, "revenue") + came, "cost": side(under, "expense") - lost,
                   "directRevenue": side(own, "revenue"), "holds": sum(now.last[c] for c in under if of(c).element == "asset"),
                   "directHolds": sum(now.last[c] for c in own if of(c).element == "asset"),
                   "average": sum(self.waited(axis, x) for x in [*self.tree(axis), None] if name in self.up(axis, x)), "directAverage": self.waited(axis, name), "above": self.above(axis, name, None if axis == "party" else "related"), "owedToUs": sum(now.last[c] for c in under if KINDS.get(of(c).code) == "owed-to-us"),
                   "owedByUs": -sum(now.last[c] for c in under if of(c).element == "liability"), "tied": sum(now.last[c] for c in under if of(c).line == "restricted")}

    @functools.lru_cache(None)
    def waited(self, axis, name):
        now, mine = self.now, {c for c in self.book.cells if of(c).element == "asset" and (getattr(c, axis) or None) == name}
        level, marks = sum(now.first[c] for c in mine), sorted({now.start, *(e.effective for e in now.during), now.end})
        if now.start == now.end:
            return level
        held = 0
        for start, end in zip(marks, marks[1:]):
            held += level * (end - start)
            level += sum(d for e in now.during if e.effective == end for m in e.moves for c, d in ends(m) if c in mine)
        return (2 * abs(held) + now.end - now.start) // (2 * (now.end - now.start)) * (1 if held > 0 else -1)

    def lives(self, name):
        return any(p["id"] == name and p["level"] in ("order", "project") for p in self.listed("purpose")) and self.active(name)

    def whole_life(self, name, under, own):
        last = lambda cells, element: natural(element, sum(self.now.last[c] for c in cells if of(c).element == element))
        (came, lost), direct = self.carried_over(self.now, name, True), sum(self.carried_over(self.now, name, True, True))
        revenue, cost = last(under, "revenue") + came, last(under, "expense") - lost
        return {"revenue": revenue, "cost": cost, "net": revenue - cost, "direct": last(own, "revenue") - last(own, "expense") + direct, "elsewhere": self.elsewhere(name, True),
                "friendly": self.leaning("purpose", name, True)}

    def in_force(self, known):
        rows = [r for r in known["revisions"] if int(r["effectiveMs"]) <= self.now.end and int(r["admittedMs"]) <= self.now.known]
        return rows[-1] if rows else None

    def trail_of(self, entries, cells):
        return followed((e, d) for e in entries for m in e.moves for c, d in ends(m) if c in cells)

    def net_of(self, look, cells):
        return -sum(look.turn(c) for c in cells if earning(c))

    def cut(self, axis):
        now, out = self.now, []
        for part in self.parts(axis):
            under, known, name = part["under"], part["known"], part["id"]
            net_in = lambda look, cells=under, own=False: self.net_of(look, cells) + (sum(self.carried_over(look, name, own=own)) if axis == "purpose" else 0)
            passed = self.passed_on(now, name) if axis == "purpose" else []
            live = passed or any(now.moved(c) for c in under if earning(c)) or any(map(net_in, self.looks()))
            busy = any(now.turn(c) for c in under if of(c).element == "time")
            committed = sum(now.last[c] for c in under if of(c).code == "memo:committed" and c.unit == "cr")
            ever = self.whole_life(name, under, part["own"]) if axis == "purpose" else {}
            leans = axis != "party" and (self.leaning(axis, name) != 0 or axis == "purpose" and ever["friendly"] != 0)
            live = live or leans or {"purpose": busy or committed != 0 or any(ever.get(k) for k in ("revenue", "cost")), "place": part["holds"] != 0 or part["average"] != 0, "party": any(part[k] for k in ("owedToUs", "owedByUs", "tied")) or axis == "party" and any(self.prices(name))}[axis]
            if known is None and not live:
                continue
            row = {"id": name}
            if axis != "party":
                row["parent"] = self.tree(axis).get(name)
            if axis == "purpose":
                row.update({k: known[k] if known else None for k in ("title", "level", "aim")})
                rule = self.in_force(known) if known else None
                row.update({mine: rule[theirs] if rule else None for mine, theirs in (("standing", "status"), ("officer", "officer"), ("authority", "authority"), ("ceiling", "ceiling"))})
            else:
                row["kind"] = known["kind"] if known else "unknown" if axis == "party" and name else None
            sums = collections.Counter()
            for c in under:
                if earning(c):
                    sums[head(c)] -= now.turn(c)
            for _, c, amount in passed:
                sums[head(c)] -= amount
            row.update(listed=known is not None, lines=[{"line": CHART[at].line, "amount": str(v)} for at, v in sorted(sums.items()) if v], revenue=str(part["revenue"]),
                       cost=str(part["cost"]), net=str(net_in(now)), direct=str(net_in(now, part["own"], True)))
            if axis == "party":
                row.update(zip(("above", "gained", "lost"), map(str, (part["above"], *self.prices(name)))))
            else:
                row["friendly"] = big(self.leaning(axis, name))
            row.update({k: str(part[k]) for k in {"purpose": (), "place": ("holds", "directHolds", "average", "directAverage"), "party": ("owedToUs", "owedByUs", "tied")}[axis]})
            if axis == "purpose":
                row.update(inherited=str(-sum(amount for _, _, amount in passed)), elsewhere=str(self.elsewhere(name)), committed=str(committed), active=self.active(name), span="start" if self.lives(name) else "period", toDate={k: big(v) for k, v in ever.items() if k != "friendly"},
                           case=self.aim_of(name).show() if self.aim_of(name) else None)
            row["prior"] = self.prior(net_in)
            row.update(followed([*((p.entry, p.delta) for p in now.posts(now.during, lambda c: earning(c) and c in under)), *((e, amount) for e, _, amount in passed)]))
            out.append(row)
        return out

    def active(self, name):
        about = lambda purpose: name in self.up("purpose", purpose)
        return any(about(e.at["purpose"]) and (e.at["purpose"] in self.tree("purpose") or not e.at["purpose"]) or e.touches(lambda c: about(c.purpose)) for e in self.now.during) or bool(self.passed_on(self.now, name)) or bool(name) and self.stirred(name)

    def purposes(self):
        return self.cut("purpose")

    def places(self):
        return self.cut("place")

    def parties(self):
        return self.cut("party")

    def standing(self, name):
        return next((p["level"] for p in self.listed("purpose") if p["id"] == name), "standing") in ("initiative", "standing")

    @functools.lru_cache(None)
    def goals(self):
        now, out = self.now, {}
        goals = {(p["id"], g["metric"]): int(g["amount"]) for p in self.listed("purpose") for g in p["goals"]}
        sets = {p["id"]: int(p["revisions"][0]["admittedMs"]) for p in self.listed("purpose") if p["revisions"]}
        results = [c for c in self.book.cells if of(c).code in ("outcome:achieved", "outcome:claimed")]
        keys = set(goals) | {(name, c.unit[7:]) for c in results for name in self.up("purpose", c.purpose)}
        order = [*self.tree("purpose"), None]
        for name, metric in sorted(keys, key=lambda k: (order.index(k[0]), k[1])):
            under = [c for c in results if c.unit[7:] == metric and name in self.up("purpose", c.purpose)]
            done, said = ([c for c in under if of(c).code == code] for code in ("outcome:achieved", "outcome:claimed"))
            turn, last = (lambda look, cells: sum(look.turn(c) for c in cells)), (lambda cells: sum(now.last[c] for c in cells))
            standing, seen = self.standing(name), any(now.moved(c) for c in done)
            ever = seen or any(now.first[c] for c in done)
            stated, recorded = goals.get((name, metric)), seen if standing else ever
            goal = stated or None
            measure, told = (turn(now, done), turn(now, said)) if standing else (last(done), last(said))
            costs = [c for c in self.book.cells if of(c).element == "expense" and name in self.up("purpose", c.purpose)]
            about = lambda purpose: purpose and name in self.up("purpose", purpose)
            begun = next((e.effective for e in now.all if about(e.at["purpose"]) or e.touches(lambda c: about(c.purpose))), None) if name else None
            late = goal is not None and name in sets and begun is not None and sets[name] > begun
            state = "no-goal" if goal is None else "set-late" if late else "unknown" if not recorded else "reached" if measure >= goal else "short"
            own = [c for c in done if (c.purpose or None) == name]
            spent = [sum(p[2] for p in self.passed_on(now, name, anytime) if of(p[1]).element == "expense") for anytime in (False, True)]
            row = {"purpose": name, "metric": metric, "goal": big(stated), "span": "period" if standing else "start",
                   "achieved": str(turn(now, done)) if seen else None, "direct": str(turn(now, own)) if seen else None, "claimed": str(turn(now, said)),
                   "toDate": str(last(done)) if ever else None, "claimedToDate": str(last(said)),
                   "missing": str(max(goal - measure, 0)) if goal is not None and recorded else None, "state": state, "cost": str(turn(now, costs) + spent[0]),
                   "costToDate": str(last(costs) + spent[1]), "setMs": big(sets.get(name)), "begunMs": big(begun), "prior": self.prior(lambda look: turn(look, done))}
            row.update(followed((p.entry, p.delta) for p in now.posts(now.during if standing else now.all, lambda c: c in done)))
            out[(name, metric)] = {"row": row, "measure": measure, "told": told, "recorded": recorded, "goal": goal, "late": late}
        return out

    def outcomes(self):
        return [g["row"] for g in self.goals().values()]

    def hours(self):
        now, span = self.now, self.now.end - self.now.start
        busy = lambda c: of(c).element == "time" and of(c).line in ACTS
        pilots = {name for name, kind in self.kinds.items() if kind == "member"} | {c.actor for c in self.book.cells if busy(c) and now.moved(c)}
        out = []
        for name in sorted(pilots):
            posts = now.posts(now.during, lambda c: busy(c) and c.actor == name)
            acts = {act: sum(p.delta for p in posts if of(p.cell).line == act) for act in ACTS}
            told = sum(acts.values())
            out.append({"pilot": word(name), "span": str(span) if name else None, **shown(acts), "recorded": str(told), "notRecorded": str(span - told) if name else None,
                        **followed((p.entry, p.delta) for p in posts)})
        return out

    def instruments(self):
        now, out = self.now, []
        books = [c for c in self.book.cells if of(c).code in ("holder:register", "holder:outstanding")]
        for unit, lot in sorted({(c.unit, c.lot) for c in books}):
            held, issue = ([c for c in books if (c.unit, c.lot) == (unit, lot) and of(c).code == code] for code in ("holder:register", "holder:outstanding"))
            sums = collections.Counter()
            for e in now.during:
                for m in e.moves:
                    a, b = m.a in held, m.b in held
                    if a and of(m.b).code == "holder:register":
                        sums["transferred"] += m.amount
                    elif b and of(m.a).code != "holder:register":
                        sums["issued" if of(m.a).code == "holder:outstanding" else "other"] += m.amount
                    elif a and of(m.b).code == "holder:outstanding":
                        sums["retired"] += m.amount
                    elif a:
                        sums["other"] -= m.amount
            touched = [e.id for e in now.all if e.touches(lambda c: c in held)]
            live = [c for c in held if now.first[c] or now.moved(c)]
            out.append({"unit": unit, "lot": word(lot), "opening": str(sum(now.first[c] for c in held)), **{k: str(sums[k]) for k in ("issued", "retired", "transferred", "other")},
                        "closing": str(sum(now.last[c] for c in held)), "outstanding": str(-sum(now.last[c] for c in issue)),
                        "holders": str(sum(1 for c in live if now.last[c])), "count": str(len(touched)), "entries": touched,
                        "detail": [{"party": word(c.party), "opening": str(now.first[c]), "in": str(now.debit[c]), "out": str(now.credit[c]), "closing": str(now.last[c]),
                                    **followed((p.entry, p.delta) for p in now.posts(now.all, lambda x: x == c))} for c in live]})
        return out

    def outsiders(self):
        last = self.now.last
        net = sum(last[c] for c in self.book.cells if of(c).element in ("asset", "liability"))
        issues = {}
        for c in self.book.cells:
            if c.unit.startswith("share:") and of(c).code.startswith("holder:") and last[c]:
                issues.setdefault(c.unit, []).append(c)
        issues = {unit: ({c: last[c] for c in cells if of(c).code == "holder:register"}, -sum(last[c] for c in cells if of(c).code == "holder:outstanding")) for unit, cells in issues.items()}
        issues = {unit: x for unit, x in issues.items() if x[1] or sum(units for c, units in x[0].items() if c.party)}
        row = {"netAssets": str(net), "unit": None, "shares": None, "held": None, "amount": None}
        if not issues:
            return {**row, "shares": "0", "held": "0", "amount": "0"}
        unit, (holders, issued) = next(iter(issues.items()))
        shares = sum(units for c, units in holders.items() if c.party)
        if len(issues) > 1 or shares != issued:
            return row
        held = sum(units for c, units in holders.items() if c.party and self.kinds.get(c.party, "unknown") not in ("self", "member"))
        return {**row, "unit": unit, "shares": str(shares), "held": str(held), "amount": str(share(net, held, shares))}

    @functools.lru_cache(None)
    def roots(self):
        cleared = collections.Counter()
        for e in self.now.all:
            for m in e.moves:
                if m.clears:
                    cleared[m.clears] += m.amount
        out = []
        for e in self.now.all:
            for i, m in enumerate(e.moves):
                if not m.clears and is_open(m.a) != is_open(m.b):
                    rest = m.amount - cleared[f"{e.id}:{i}"]
                    if rest > 0:
                        out.append(Root(e, i, rest, is_open(m.a), *((m.a, m.b) if is_open(m.a) else (m.b, m.a))))
        return out

    def kind(self, c):
        code = of(c).code
        if code == "asset:plant":
            return "tied-up" if c.account.split(":")[2:3] == ["building"] else None
        if code == "asset:stock":
            return "tied-up" if c.lot else None
        if code == "memo:open":
            return "work" if is_contract(c) else None
        if code in ("memo:claimed", "memo:exposed") and c.account.split(":")[2:3] == ["pledge"]:
            return "pledged"
        if code in KINDS:
            return KINDS[code] if of(c).element not in ("held", "custody", "in", "out") or real(c) else None
        return "owed-by-us" if of(c).element == "liability" else None

    @functools.lru_cache(None)
    def afterwards(self):
        fell, again, back = (collections.Counter() for _ in range(3))
        for e in self.now.later:
            for m in e.moves:
                sure = self.recorded(e) and m.basis != "asserted"
                if sure and m.clears and (is_open(m.b) or self.solid(m.b)):
                    back[m.clears] += m.amount
                for (c, delta), other in zip(ends(m), (m.b, m.a)):
                    kind, falls = self.kind(c), delta if of(c).element == "in" else -delta
                    returns = self.solid(other) and (kind == "missing" or self.kind(other) != kind)
                    settles = returns if kind in ("owed-to-us", "tied-up", "missing") else kind in RESTING
                    if settles and (sure or falls < 0):
                        fell[c] += falls
        for c, falls in fell.items():
            if self.held_by(c):
                again[c.party, c.unit] += max(0, -falls)
        return fell, again, back

    def held_by(self, c):
        return self.kind(c) == "owed-to-us" or self.kind(c) == "tied-up" and bool(c.party)

    @functools.lru_cache(None)
    def waiting(self):
        return Waiting(self.now.all, self.kind, lambda c: of(c).code, self.solid, self.now.end, self.idle, sort_key)

    @functools.lru_cache(None)
    def opens(self):
        now, out, waiting = self.now, [], self.waiting()
        fell, again, back = self.afterwards()
        again = again.copy()
        once = lambda entries: sorted({e.id: e for e in entries}.values(), key=lambda e: e.key())

        def came_back(c, amount):
            came = max(0, fell[c])
            if self.held_by(c):
                gone = min(came, again[c.party, c.unit])
                again[c.party, c.unit] -= gone
                came -= gone
            return min(came, amount)

        def finish(kind, c, wrong, due, pieces, settled=None):
            ages, late, rests, waits = collections.Counter(), 0, [], []
            cost = self.set_aside(now).get(c) if kind == "tied-up" and not wrong else None
            if settled is None:
                left, settled = came_back(c, sum(part for _, _, part, _ in pieces)) if kind in RESTING and not wrong else 0, []
                for _, _, part, _ in pieces:
                    settled.append(min(part, left))
                    left -= settled[-1]
            for (e, start, part, spoken), came in zip(pieces, settled):
                ages[next(name for name, limit in AGES if limit is None or now.end - start < limit)] += part
                if kind in RESTING and not wrong and now.end - runs_from(start, spoken, due) > self.idle and part > came:
                    late += part - came
                    rests.append(e)
                    waits.append((e, part - came))
            runs, _, evidence = min((runs_from(start, spoken, due), i, spoken) for i, (_, start, _, spoken) in enumerate(pieces))
            renewed = sum(part for e, start, part, _ in pieces if start < e.effective)
            out.append(Open(kind, c, sum(part for _, _, part, _ in pieces), wrong, min(e.effective for e, _, _, _ in pieces), due, evidence, runs, max(now.end - runs, 0), sum(settled), late, renewed, ages,
                            once(e for e, _, _, _ in pieces), once(rests), [(e, part) for e, _, part, _ in pieces], cost, share(cost or 0, late, abs(now.last[c])), waits))
        for c in sorted(self.book.cells, key=sort_key):
            kind, closing = self.kind(c), now.last[c]
            if not kind or not closing:
                continue
            wrong = closing > 0 if of(c).element in ("liability", "in") or kind == "allowance" else closing < 0
            if wrong:
                kind = {"owed-to-us": "owed-by-us", "owed-by-us": "owed-to-us"}.get(kind, kind)
            finish(kind, c, wrong, waiting.due(c), [(p.entry, p.start, abs(p.amount), waiting.since(c, p.entry, p.seen)) for p in waiting.parts[c]])
        for c, outward in sorted({(r.open, not r.inward) for r in self.roots()}, key=lambda k: (sort_key(k[0]), k[1])):
            mine = [r for r in self.roots() if (r.open, not r.inward) == (c, outward)]
            sums = {}
            for r in mine:
                row = sums.setdefault(r.entry.id, [r.entry, 0, 0])
                row[1] += r.rest
                row[2] += min(r.rest, back[f"{r.entry.id}:{r.index}"])
            finish("missing" if outward else "found", c, False, None, [(e, e.effective, part, e.effective if waiting.is_record(e) else None) for e, part, _ in sums.values()], [came for _, _, came in sums.values()])
        return sorted(out, key=lambda o: (o.kind, of(o.cell).at, o.cell.unit))

    def open(self):
        return [{"kind": o.kind, "line": of(o.cell).line, "account": o.cell.account, "unit": o.cell.unit, **dims(o.cell), "amount": str(o.amount), "wrongSide": o.wrong,
                 "sinceMs": big(o.since), "ageMs": big(None if o.since is None else self.now.end - o.since), "dueMs": big(o.due), "evidenceMs": big(o.evidence),
                 "runsFromMs": str(o.runs), "idleMs": str(o.idle), "came": str(o.came), "past": o.late > 0, "pastAmount": str(o.late), "renewed": str(o.renewed), "cost": big(o.cost), "pastCost": None if o.cost is None else str(o.gone), "count": str(len(o.pieces)), "entries": [e.id for e in o.pieces]} for o in self.opens()]

    def ageing(self):
        out = []
        for (kind, at, unit), group in itertools.groupby(self.opens(), key=lambda o: (o.kind, of(o.cell).at, o.cell.unit)):
            group = list(group)
            ages = {name: sum(o.ages[name] for o in group) for name, _ in AGES}
            out.append({"kind": kind, "line": CHART[at].line, "unit": unit, "amount": str(sum(ages.values())), "contracts": str(len(group)), "ages": shown(ages),
                        "past": str(sum(o.late for o in group))})
        return out

    def trial(self):
        now, out = self.now, []
        for at, account, unit in sorted({(of(c).at, c.account, c.unit) for c in self.book.cells}):
            mine = [c for c in self.book.cells if (c.account, c.unit) == (account, unit)]
            opening, debit, credit = (sum(t[c] for c in mine) for t in (now.first, now.debit, now.credit))
            if opening or debit or credit:
                sizes = {e.id: sum(abs(d) for m in e.moves for c, d in ends(m) if c in mine) for e in now.during}
                ids = Listed([name for name, size in sizes.items() if size], sizes)
                out.append({"account": account, "unit": unit, "element": CHART[at].element, "line": CHART[at].line, "opening": str(opening), "debits": str(debit),
                            "credits": str(credit), "closing": str(opening + debit - credit), "count": str(len(ids)), "entries": ids})
        return out

    def public(self):
        return public(self)

    def rules(self):
        return {"issuedMs": None, "prior": None, "standard": "0.3", "policy": digest(self.source), "journal": digest(self.text), "entries": str(len(self.book.entries)), "repeats": str(self.book.repeats),
                "refs": "all", "rows": "all", "pools": self.p.get("pools", "place"), "materiality": str(self.limit),
                "limits": {"freshMs": str(self.fresh), "idleMs": str(self.idle), "lookBackMs": str(self.now.stretch), "reason": self.reason}}
