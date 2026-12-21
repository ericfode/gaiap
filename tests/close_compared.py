"""A second comparison of two statements, written from docs/statement.md"""

import hashlib
import json

ORDER = "altered restated method started stopped quantity mix place price cost other".split()
FLOWS = "operating investing financing unidentified brought-in".split()
GROWN = "brought-in contributed distributed result unidentified".split()
SPLIT = "started stopped quantity mix place price cost".split()


def scaled(value, times, over):
    if over < 0:
        times, over = -times, -over
    size = (2 * abs(value * times) + over) // (2 * over)
    return size if value * times >= 0 else -size


def income(element, line):
    return {"revenue": 1, "expense": -1}.get(element, 0)


class Compared:
    def __init__(self, first, second):
        self.texts, (self.a, self.b) = (first, second), map(json.loads, (first, second))
        old, new = self.a["period"], self.b["period"]
        self.linked = self.b["prior"] == old
        same = all(old[k] == new[k] for k in ("fromMs", "toMs"))
        self.relation = "loose" if not self.linked else "restates" if same else "next" if old["toMs"] == new["fromMs"] else "later"
        self.steps = self.walk()

    def walk(self):
        out = {}
        for section, field in (("position", "closing"), ("performance", "amount")):
            for doc in (self.a, self.b):
                for row in doc[section]:
                    step = out.setdefault((row["element"], row["line"]), {"section": section, "issued": 0, "then": 0, "now": 0, "method": 0, "to": 0})
                    step["issued" if doc is self.a else "to"] = int(row[field])
                    if doc is self.b and self.linked:
                        step.update(then=int(row["prior"]["then"]), now=int(row["prior"]["now"]))
        for step in out.values():
            if not self.linked:
                step.update(then=step["issued"], now=step["issued"])
        for note in self.b["notes"]:
            if self.linked and note["kind"] == "correction" and (note["side"], note["line"]) in out:
                out[note["side"], note["line"]]["method"] = int(note["method"])
        return out

    def lines(self):
        told = lambda amount: str(amount) if self.linked else None
        return [{"section": x["section"], "element": element, "line": line, "from": str(x["issued"]), "to": str(x["to"]), "change": str(x["to"] - x["issued"]),
                 "altered": told(x["then"] - x["issued"]), "restated": told(x["now"] - x["then"] - x["method"]), "method": told(x["method"]), "moved": str(x["to"] - x["now"])}
                for (element, line), x in self.steps.items()]

    def history(self, sign):
        total = lambda pick: sum(sign(*key) * pick(x) for key, x in self.steps.items())
        parts = (total(lambda x: x["then"] - x["issued"]), total(lambda x: x["now"] - x["then"] - x["method"]), total(lambda x: x["method"]))
        return [(name, amount if self.linked else None) for name, amount in zip(ORDER, parts)]

    def later(self, sign):
        return [("moved", sum(sign(*key) * (x["to"] - x["now"]) for key, x in self.steps.items()))]

    def sides(self):
        for row in self.b["resources"]:
            yield row, row, True, 1
            if self.linked:
                yield row, row["prior"]["now"], False, 0
        for row in () if self.linked else self.a["resources"]:
            yield row, row, True, 0

    def goods(self):
        out = {}
        for row, source, printed, side in self.sides():
            sold = source["out"]["sold"] if printed else source["sold"]
            places = out.setdefault(row["item"] or "", {})
            places.setdefault(row["place"] or "", [(0, 0, 0), (0, 0, 0)])[side] = (int(sold), int(source["earned"]), int(source["released"]))
        return out

    def shelves(self):
        wide, sums, out = "entity" in (self.a["rules"]["pools"], self.b["rules"]["pools"]), {}, {}
        for row, source, printed, side in self.sides():
            service = source["states"]["service"] if printed else source["service"]
            slot = sums.setdefault((row["item"] or "", "" if wide else row["place"] or ""), [[0] * 4, [0] * 4])[side]
            for i, amount in enumerate((int(source["closing"]) - int(service), source["cost"], source["aside"]["units"], source["aside"]["cost"])):
                slot[i] += int(amount)
        for (item, place), pair in sums.items():
            for aside in (False, True):
                halves = []
                for units, cost, apart, own in pair:
                    tied = own if own or not units else scaled(cost, apart, units)
                    halves.append((apart, 0, tied) if aside else (units - apart, 0, cost - tied))
                out.setdefault(item, {})[place, aside] = halves
        return out

    def split(self, goods, worth, last):
        rows, spread = [], []
        for item in sorted(goods):
            places = list(goods[item].values())
            old, new = (tuple(sum(pair[side][i] for pair in places) for i in range(3)) for side in (0, 1))
            if not any(old) and not any(new):
                continue
            start, end = worth(old), worth(new)
            row = dict.fromkeys(SPLIT, 0)
            if old[0] <= 0:
                row["started"] = end - start
            elif new[0] <= 0:
                row["stopped"] = end - start
            else:
                at_old = lambda i: sum(scaled((was if was[0] > 0 else old)[i], now[0], (was if was[0] > 0 else old)[0]) for was, now in places)
                resized = worth([scaled(part, new[0], old[0]) for part in old])
                placed = worth([at_old(i) for i in range(3)])
                row.update(quantity=resized - start, place=placed - resized)
                for name, part in last(at_old, new).items():
                    row[name] = part
                spread.append((old[1], scaled(old[1], new[0], old[0]), start, resized - start))
            rows.append({"item": item or None, "unitsFrom": str(old[0]), "unitsTo": str(new[0]), "from": str(start), "to": str(end), **{k: str(v) for k, v in row.items()}})
        return {k: sum(int(row[k]) for row in rows) for k in SPLIT}, rows, spread

    def everything(self):
        sales, sold, _ = self.split(self.goods(), lambda f: f[1], lambda at_old, new: {"price": new[1] - at_old(1)})
        margin, gained, spread = self.split(self.goods(), lambda f: f[1] - f[2], lambda at_old, new: {"price": new[1] - at_old(1), "cost": at_old(2) - new[2]})
        stock, kept, _ = self.split(self.shelves(), lambda f: f[2], lambda at_old, new: {"cost": new[2] - at_old(2)})
        base, moved = sum(x[0] for x in spread), sum(x[3] for x in spread)
        margin["quantity"] = scaled(sum(x[2] for x in spread), sum(x[1] for x in spread) - base, base) if base > 0 else moved
        margin["mix"] = moved - margin["quantity"]
        a, b, only = self.a, self.b, lambda *lines: lambda element, line: int((element, line) in lines)
        line = lambda doc: sum(int(row["amount"]) for row in doc["performance"] if row["line"] == "sales")
        cost = lambda doc: sum(int(row["cost"]) for row in doc["resources"])
        last = lambda doc: next(int(row["amount"]) for row in doc["equity"] if row["line"] == "closing")
        assets = lambda element, _: {"asset": 1, "liability": -1}.get(element, 0)
        money, follows = only(("asset", "cash"), ("asset", "restricted")), self.relation == "next"
        rest = [(f"other:{name}", income(element, name) * (x["to"] - x["now"])) for (element, name), x in sorted(self.steps.items())
                if income(element, name) and name not in ("sales", "cost-of-sales") and x["to"] != x["now"]]
        flows = [(name, int(b["liquidity"][name])) for name in FLOWS]
        grown = [(row["line"], int(row["amount"])) for row in b["equity"] if row["line"] in GROWN]
        pick = lambda sums, *without: [(name, sums[name]) for name in SPLIT if name not in without]
        measures = [("sales", line(a), line(b), self.history(only(("revenue", "sales"))) + pick(sales, "mix", "cost")),
                    ("net-result", int(a["result"]["net"]), int(b["result"]["net"]), self.history(income) + pick(margin) + rest),
                    ("stock", cost(a), cost(b), self.history(only(("asset", "stock"))) + pick(stock, "mix", "price")),
                    ("cash", int(a["liquidity"]["closing"]), int(b["liquidity"]["closing"]), self.history(money) + (flows if follows else self.later(money))),
                    ("net-assets", last(a), last(b), self.history(assets) + (grown if follows else self.later(assets)))]
        for name, start, end, parts in measures:
            assert sum(amount or 0 for _, amount in parts) == end - start, f"the parts of {name} do not sum to its change"
        show = lambda name, start, end, parts: {"measure": name, "from": str(start), "to": str(end), "change": str(end - start),
                                                "parts": [{"part": part, "amount": None if amount is None else str(amount)} for part, amount in parts]}
        label = lambda doc, text: {"statement": "sha256:" + hashlib.sha256(text.encode()).hexdigest(), "status": doc["status"], "period": doc["period"],
                                   "spanMs": str(int(doc["period"]["toMs"]) - int(doc["period"]["fromMs"]))}
        intact = not self.linked or all(x["then"] == x["issued"] for x in self.steps.values())
        return {"format": "gaiap-comparison/1", "entity": a["entity"], "epoch": a["epoch"], "relation": self.relation, "a": label(a, self.texts[0]), "b": label(b, self.texts[1]),
                "order": ORDER, "measures": [show(*m) for m in measures], "lines": self.lines(), "sales": sold, "margin": gained, "stock": kept,
                "checks": {"parts-sum-to-change": True, "history-unaltered": intact}}
