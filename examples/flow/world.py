"""Write the small invented journals and policies that docs/flows.md explains."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOUR = 3_600_000
DAY = 24 * HOUR


def end(text):
    account, *dims = text.split()
    loose = {"lot": None} if account.startswith(("asset:stock", "held:")) else {}
    return {"account": account, **loose, **dict(dim.split("=") for dim in dims)}


class Books:
    def __init__(self):
        self.rows = []

    def entry(self, name, hour, kind, at, *moves, evidence=None, corrects=None, admitted=None):
        ms = int(hour * HOUR)
        known = ms if admitted is None else int(admitted * HOUR)
        self.rows.append({
            "format": "gaiap-ledger/2", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind,
            "effectiveMs": str(ms), "observedMs": str(known), "admittedMs": str(known), "revision": 2 if corrects else 1,
            "corrects": corrects, "evidence": [f"receipt-{name}"] if evidence is None else evidence,
            "at": dict(dim.split("=") for dim in at.split()),
            "moves": [{"unit": m[0], "amount": str(int(m[1])), "from": end(m[2]), "to": end(m[3]),
                       "basis": m[4] if len(m) > 4 else "observed", "clears": m[5] if len(m) > 5 else None} for m in moves]})

    def text(self):
        return "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in self.rows)


def purpose(name, parent=None, aim="make", level="standing", title=None, goals=(), revisions=()):
    return {"id": name, "parent": parent, "title": title or name.replace("-", " ").capitalize(), "level": level, "aim": aim,
            "goals": [{"metric": metric, "amount": str(amount)} for metric, amount in goals],
            "revisions": [{"revision": at + 1, "effectiveMs": str(int(start * HOUR)), "admittedMs": str(int(start * HOUR)), "status": status,
                           "officer": "steward", "authority": f"vote-{at + 1}", "ceiling": None if ceiling is None else str(ceiling)}
                          for at, (start, status, ceiling) in enumerate(revisions)]}


def policy(purposes, start=0, stop=168, known=None, materiality=0, uses=(), quotes=(), parties=()):
    return {"format": "gaiap-policy/1", "entity": "lantern",
            "period": {"fromMs": str(int(start * HOUR)), "toMs": str(int(stop * HOUR)), "knownByMs": str(int((known or stop) * HOUR))},
            "prior": None, "pools": "place", "materiality": str(materiality), "purposes": purposes,
            "places": [{"id": "quarry", "parent": None, "kind": "mine"}, {"id": "foundry", "parent": None, "kind": "refinery"},
                       {"id": "aurora", "parent": None, "kind": "station"}, {"id": "borealis", "parent": None, "kind": "station"},
                       {"id": "treasury", "parent": None, "kind": "account"}],
            "parties": [{"id": name, "kind": kind} for name, kind in parties],
            "uses": [{"item": item, "place": place, "designation": what} for item, place, what in uses],
            "quotes": [{"item": item, "place": place, "side": side, "price": str(price), "depth": None, "atMs": str(int(hour * HOUR))}
                       for item, place, side, price, hour in quotes],
            "baseline": None, "public": None}


CASH = "asset:cash place=treasury"


def plates():
    books = Books()
    books.entry("e1", 0, "open", "place=treasury", ("cr", 100000, "equity:opening", CASH, "asserted"))
    books.entry("e2", 2, "buy", "place=quarry item=fuel purpose=mine-ore actor=pilot-1 party=vega",
                ("cr", 2400, CASH, "asset:stock"), ("item:fuel", 120, "in:bought", "held:free"))
    books.entry("e3", 6, "mine", "place=quarry lot=run-1 purpose=mine-ore actor=pilot-1",
                ("cr", 2000, "asset:stock item=fuel", "asset:wip", "allocated"), ("item:fuel", 100, "held:free", "out:spent"),
                ("cr", 1000, CASH, "asset:wip"), ("ms", 4 * HOUR, "time:available", "time:work"),
                ("cr", 3000, "asset:wip", "asset:stock item=ore", "allocated"), ("item:ore", 400, "in:mined", "held:free"))
    books.entry("e4", 9, "haul", "place=foundry purpose=haul-ore actor=pilot-2",
                ("cr", 3000, "asset:stock place=quarry item=ore", "asset:stock item=ore", "allocated"),
                ("item:ore", 400, "held:free place=quarry", "held:free"),
                ("cr", 200, "asset:stock place=quarry item=fuel", "asset:stock item=ore", "allocated"),
                ("item:fuel", 10, "held:free place=quarry", "out:used"), ("ms", 2 * HOUR, "time:available", "time:travel"))
    books.entry("e5", 12, "start-job", "place=foundry lot=plates-7 purpose=make-plates actor=pilot-3",
                ("cr", 3200, "asset:stock item=ore", "asset:wip", "allocated"), ("item:ore", 400, "held:free", "out:spent"),
                ("cr", 800, CASH, "asset:wip"), ("ms", HOUR, "time:available", "time:work"))
    books.entry("e6", 14, "finish-job", "place=foundry lot=plates-7 purpose=make-plates actor=pilot-3",
                ("cr", 4000, "asset:wip", "asset:stock item=plates", "allocated"), ("item:plates", 40, "in:made", "held:free"))
    books.entry("e7", 18, "haul", "place=aurora purpose=sell-plates actor=pilot-2",
                ("cr", 4000, "asset:stock place=foundry item=plates", "asset:stock item=plates", "allocated"),
                ("item:plates", 40, "held:free place=foundry", "held:free"), ("ms", HOUR, "time:available", "time:travel"))
    books.entry("e8", 20, "sell", "place=aurora item=plates purpose=sell-plates actor=pilot-2 party=vega",
                ("cr", 4500, "revenue:goods", CASH), ("cr", 90, CASH, "expense:fee"),
                ("cr", 2500, "asset:stock", "expense:goods", "allocated"), ("item:plates", 25, "held:free", "out:sold"),
                ("ms", HOUR / 2, "time:available", "time:work"))
    books.entry("e9", 30, "lose", "place=aurora item=plates purpose=sell-plates actor=pilot-2",
                ("cr", 500, "asset:stock", "expense:loss", "allocated"), ("item:plates", 5, "held:free", "out:lost"))
    return books, policy([
        purpose("plates", None, "earn", "initiative", "Plates from our own ore"), purpose("mine-ore", "plates"), purpose("haul-ore", "plates", "move"),
        purpose("make-plates", "plates"), purpose("sell-plates", "plates", "earn")])


WORLD = {"plates": plates}


def main():
    for name, make in WORLD.items():
        books, rules = make()
        (HERE / f"{name}.ndjson").write_text(books.text())
        (HERE / f"{name}.policy.json").write_text(json.dumps(rules, indent=1) + "\n")


if __name__ == "__main__":
    main()
