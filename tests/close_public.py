"""The public totals of the second close: each counter, the line it comes from, and the bridge between them"""

import collections

from close_listed import Listed

GOODS = ("asset:stock", "asset:writedown")
EARNS = ("fare", "mission", "rescue", "salvage")
FOUGHT = ("battle", "fight", "pirates", "raid", "war")
TAKEN = ("boarding", "capture", "given-up", "robbery", "seizure", "theft")
WRECKED = ("accident", "collision", "decay", "self-destruction", "starvation")
INCOME = "named others plain"
OUTSIDE = {"away-from-exchanges": None, "between-members": None, "by-faction-orders": None, "own-account": None}
TABLE = {
    "battle_losses": ("ship", [], "lost", {"taken-not-destroyed": "-taken", "outside-battles": "-elsewhere"}, {"cause-of-loss": "uncaused", "kind-of-asset": "unnamed", "own-account": None}),
    "credits_earned": ("cr", ["performance/sales", "performance/services"], "sales " + INCOME, {"taken-back": "returned", "other-services": "-others", "assets-sold": "disposed"},
                       {"away-from-exchanges": None, "between-members": None, "by-faction-orders": None, "kind-of-service": "plain", "own-account": None}),
    "exchange_credits_earned": ("cr", ["performance/sales"], "sales", {"taken-back": "returned"}, OUTSIDE),
    "items_crafted": ("item", ["resources/in/made"], "made", {"assets-built": "-built"}, {"by-facilities": None, "own-account": None}),
    "missions_completed": ("mission", [], "missions", {}, {"kind-of-service": "plain", "own-account": None, "paid-without-credits": None}),
    "ore_mined": ("item", ["resources/in/mined"], "mined", {}, {"own-account": None}),
    "other_income": ("cr", ["performance/services"], INCOME, {"other-services": "-others", "assets-sold": "disposed"}, {"kind-of-service": "plain", "own-account": None, "wrecks-sold": None}),
    "posted_purchases": ("cr", ["cash/operating/stock"], "paid", {"bought-back": "rebought"},
                         {"away-from-exchanges": None, "between-members": None, "own-account": None, "tax-and-fee": None}),
    "posted_sales": ("cr", ["performance/sales"], "sales", {"taken-back": "returned"}, {"away-from-exchanges": None, "between-members": None, "own-account": None}),
    "ships_lost": ("ship", [], "lost", {"taken-not-destroyed": "-taken"}, {"cause-of-loss": "uncaused", "kind-of-asset": "unnamed", "own-account": None}),
    "time_played": ("s", ["hours"], "online", {}, {"hours-not-recorded": "unseen"}),
    "trades_completed": ("trade", [], "trades", {"taken-back": "returns", "resting-orders": "-resting"}, {**OUTSIDE, "several-fills": None}),
}


def code(cell):
    return ":".join(cell.account.split(":")[:2])


def suffix(cell):
    return (cell.account.split(":") + [None])[2]


def goods(cell):
    return cell.unit.startswith("item:")


class Public:
    def __init__(self, close, subject, ships):
        self.close, self.subject, self.ships = close, subject, ships
        self.parts = collections.defaultdict(collections.Counter)
        self.orders = {c.lot for c in close.book.cells if c.account.split(":")[:3] in (["memo", "open", "ask"], ["memo", "open", "bid"])}
        self.lots = {}
        self.lent = {t["link"].id for t in close.taken_out()}
        self.fetched = {t["ends"][1].id: t["plant"] for t in close.taken_out() if len(t["ends"]) > 1}
        gone = close.gone_home(close.now)[1]
        self.home = {key for key, steps in gone.items() if any(code(e.moves[i].a) != "held:service" for e, i, _ in steps)}
        self.sending = {(e.id, i) for key in self.home for e, i, _ in gone[key]}
        during = set(e.id for e in close.now.during)
        for deal in close.deals(close.now).values():
            entries = sorted((e for e in deal if e.id in during), key=lambda e: e.revision)
            if entries:
                self.read(entries)
        self.sink()
        if self.unseen():
            self.parts["unseen"][None] = 1

    def mine(self, entry, move):
        for key in ("actor", "place"):
            wanted = self.subject.get(key)
            if wanted and wanted not in ({getattr(move.a, key), getattr(move.b, key)} - {""} or {entry.at[key]}):
                return False
        return True

    def read(self, entries):
        root, home = entries[0].id, {item for start, item in self.home if start == self.close.book.starts[entries[0].id]}
        revenue, bought, sold = collections.Counter(), collections.Counter(), collections.Counter()
        missions = price = cash = waived = refunded = went = fetched = 0
        handed = collections.Counter()
        asset = rests = sends = False
        for e in entries:
            lent = e.id in self.lent
            for i, m in enumerate(e.moves):
                if m.a.unit.startswith("unpriced:") or not self.mine(e, m):
                    continue
                a, b = code(m.a), code(m.b)
                self.parts["paid"][e.id] += self.bill(m)
                self.credits(e, m)
                self.units(e, m)
                sends = sends or (e.id, i) in self.sending
                for near, far, signed in ((m.a, m.b, m.amount), (m.b, m.a, -m.amount)):
                    kind, other = code(near), code(far)
                    revenue[near] += signed if kind == "revenue:goods" else 0
                    waived -= signed if lent and kind == "revenue:goods" else 0
                    missions += signed if kind == "revenue:service" and suffix(near) == "mission" else 0
                    back = kind in (*GOODS, "revenue:gain") and near.item in home and self.claim(far)
                    went += signed if back else 0
                    fetched += signed if back and kind in GOODS and other in ("asset:cash", "asset:restricted") else 0
                    owed = kind == "revenue:gain" and (back or other == "liability:borrowed" and e.id in self.fetched)
                    price += signed if kind in ("asset:plant", "asset:wear", "revenue:gain") and self.claim(far) and not owed else 0
                    refunded -= signed if lent and kind in ("asset:plant", "asset:wear", "revenue:gain") and self.claim(far) else 0
                    cash += signed if kind in ("asset:cash", "asset:restricted") and other not in GOODS else 0
                    bought[near] += signed if kind == "in:bought" and other != "held:service" else 0
                    sold[near] -= signed if kind == "out:sold" and other != "held:service" else 0
                    handed[near] += signed if lent and kind == "out:sold" and other != "held:service" else 0
                    asset = asset or kind in ("asset:plant", "asset:wear") or (kind, other) == ("out:sold", "held:service")
                spoken = any(k.startswith(("asset:stock", "asset:plant", "asset:wear", "revenue:goods", "revenue:service", "revenue:gain", "expense:loss", "held:service", "in:bought", "in:mined", "in:made",
                                           "out:sold", "out:lost")) or k in ("asset:cash", "asset:restricted") or self.online(k) or self.claim(c) for k, c in ((a, m.a), (b, m.b)))
                rests = rests or spoken and bool({m.a.lot, m.b.lot, e.at["lot"]} & self.orders)
        trade = any(v > 0 for v in (bought | sold).values())
        back = any(v < 0 for v in sold.values()) or any(self.fetched.get(e.id) is False for e in entries)
        self.parts["returned"][root] += sum(max(0, -v) for v in revenue.values()) + max(0, waived) + max(0, went)
        self.parts["disposed"][root] += max(0, price) + max(0, refunded) if asset else 0
        self.parts["missions"][root] += missions > 0
        self.parts["trades"][root] += trade
        self.parts["returns"][root] += (back or sends or any(v > 0 for v in handed.values())) and not trade
        self.parts["resting"][root] += trade and rests
        self.parts["rebought"][root] += fetched + (cash if back else 0)

    def claim(self, cell):
        return code(cell) in ("asset:cash", "asset:restricted", "asset:receivable", "asset:allowance", "asset:advance", "asset:lent") or cell.account.startswith("liability:")

    def online(self, kind):
        return kind.startswith("time:") and kind not in ("time:offline", "time:available")

    def bill(self, m):
        paid = lambda c: code(c) in ("asset:cash", "asset:restricted")
        stock = lambda c: code(c) in GOODS
        if not m.clears:
            return m.amount * ((paid(m.a) and stock(m.b)) - (stock(m.a) and paid(m.b)))
        source, _, index = m.clears.rpartition(":")
        root = self.close.book.by_id[source].moves[int(index)]
        if self.close.book.by_id[source] not in self.close.now.during or paid(root.a) == paid(root.b):
            return m.amount * ((paid(m.a) and stock(m.b)) - (stock(m.a) and paid(m.b)))
        return m.amount * ((paid(root.a) and stock(m.b)) - (paid(root.b) and stock(m.a)))

    def credits(self, e, m):
        for cell, signed in ((m.a, m.amount), (m.b, -m.amount)):
            if code(cell) == "revenue:goods":
                self.parts["sales"][e.id] += signed
            if code(cell) == "revenue:service":
                self.parts["plain" if suffix(cell) is None else "named" if suffix(cell) in EARNS else "others"][e.id] += signed
            if self.online(code(cell)):
                self.parts["online"][e.id] -= signed

    def units(self, e, m):
        for cell, other, signed in ((m.a, m.b, m.amount), (m.b, m.a, -m.amount)):
            if code(cell) in ("in:made", "in:mined") and goods(cell):
                self.parts[code(cell)[3:]][e.id] += signed
                self.parts["built"][e.id] += signed if code(cell) == "in:made" and code(other) == "held:service" else 0
            wrecked = (code(cell) == "expense:loss" and code(other) in ("asset:plant", "asset:wear"), code(cell) == "out:lost" and code(other) == "held:service")
            if any(wrecked):
                lot = other.lot or cell.lot or e.at["lot"]
                item = other.unit.partition(":")[2] or other.item or e.at["item"]
                ship = lot.startswith("ship") and not lot[4:5].isalnum() or item in (self.ships or ())
                row = self.lots.setdefault(lot, {"entry": e, "cr": 0, "units": 0, "ship": False, "cause": None})
                row["cr"] -= signed * wrecked[0]
                row["units"] -= signed * wrecked[1]
                row["ship"] = row["ship"] or ship
                near = suffix(cell) if wrecked[0] else None
                row["cause"] = row["cause"] or near or next((suffix(c) for x in e.moves for c in (x.a, x.b) if code(c) == "expense:loss" and suffix(c)), None)

    def sink(self):
        for row in self.lots.values():
            count = row["units"] if row["units"] > 0 else int(row["cr"] > 0)
            if not count:
                continue
            if not row["ship"]:
                self.parts["unnamed"][row["entry"].id] += count if self.ships is None else 0
                continue
            fate = "taken" if row["cause"] in TAKEN else "elsewhere" if row["cause"] in WRECKED else None if row["cause"] in FOUGHT else "uncaused"
            for part in ("lost", fate):
                if part:
                    self.parts[part][row["entry"].id] += count

    def unseen(self):
        rest = {row["pilot"]: int(row["notRecorded"]) for row in self.close.hours() if row["pilot"]}
        if self.subject.get("place"):
            return True
        if self.subject.get("actor"):
            return rest.get(self.subject["actor"], 1) > 0
        return not rest or any(v > 0 for v in rest.values())

    def total(self, names):
        out = collections.Counter()
        for name in names.split():
            for key, amount in self.parts[name.lstrip("-")].items():
                out[key] += -amount if name.startswith("-") else amount
        return out


def followed(close, sums):
    ids = [e.id for e in close.now.during if sums.get(e.id)]
    return {"count": str(len(ids)), "entries": Listed(ids, sums)}


def public(close):
    rules = close.p.get("public")
    subjects = rules["subjects"] if rules else [{"id": f"faction:{close.book.entity}"}]
    said = {(row["subject"], row["metric"], row["why"]): int(row["amount"]) for row in (rules or {}).get("bridge") or []}
    heard = {key: {e.at[key] for e in close.now.all} | {getattr(c, key) for e in close.now.all for m in e.moves for c in (m.a, m.b)} for key in ("actor", "place")}
    known = {s["id"]: all(s[key] in heard[key] for key in heard if s.get(key)) for s in subjects}
    books = {s["id"]: Public(close, s, (rules or {}).get("ships")) for s in subjects if known[s["id"]]}
    out = []
    for metric, (unit, of, line, bridge, gaps) in TABLE.items():
        for s in subjects:
            sure, book = known[s["id"]], books.get(s["id"])
            sums = book.total(line) if sure else {}
            base = sum(sums.values()) // (1000 if unit == "s" else 1)
            rows = []
            for why, part in bridge.items() if sure else ():
                found = book.total(part)
                if sum(found.values()):
                    rows.append({"why": why, "amount": str(sum(found.values())), "stated": False, **followed(close, found)})
            stated = [(why, said[s["id"], metric, why]) for why in gaps if (s["id"], metric, why) in said]
            rows += [{"why": why, "amount": str(amount), "stated": True, "count": "0", "entries": []} for why, amount in stated]
            open_ones = [why for why, part in gaps.items() if sure and why not in dict(stated) and (part is None or any(book.parts[part].values()))]
            amount = base + sum(int(row["amount"]) for row in rows)
            out.append({"metric": metric, "subject": s["id"], "actor": s.get("actor"), "place": s.get("place"), "unit": unit, "fromMs": close.p["period"]["fromMs"], "toMs": close.p["period"]["toMs"], "of": of,
                        "line": str(base) if sure else None, "bridge": rows, "amount": str(amount) if sure else None, "mustShow": str(amount) if sure and not open_ones else None,
                        "notRecorded": open_ones, **followed(close, sums)})
    return out
