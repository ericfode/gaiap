"""Invent small worlds of events that go wrong as often as real ones."""

import copy
import random

from book_replay import CLAIMS, COST, INCOME, LOT, LOTS, MONEY, PARTY, PLACE, code, replay


STATIONS = ["foundry", "aurora", "borealis", "quarry"]
TILLS = ["treasury", "wallet:pilot-1", "wallet:pilot-2"]
ITEMS = ["ore", "plate", "fuel", "scanner"]
PURPOSES = ["plates", "bring-ore", "smelt", "sell-plates", "guest-water", "search", "fleet"]
OTHERS = ["vega", "kestrel", "yard", "bank", "empire"]
US = {"lantern", "pilot-1", "pilot-2", "pilot-3"}
KINDS = ("open buy buy buy gain collect begin begin begin begin amend move move move use use spend spend work achieve post yield yield yield sell sell sell earn pay apply lose "
         "close close impair gap count count count count").split()


class World:
    def __init__(self, seed, size):
        self.pick, self.events, self.refused, self.clock, self.serial = random.Random(seed), [], [], 0, 0
        self.books, self.pace = replay([], US)[0], self.one([0.75, 0.75, 0.2])
        self.tell("open", {}, {"balances": [{"as": "cash", "place": till, "amount": "50000"} for till in TILLS],
                               "goods": [{"item": item, "units": "40", "amount": str(self.pick.randint(1, 900)), "place": place} for item in ITEMS for place in self.pick.sample(STATIONS, 2)],
                               "plant": [{"lot": f"ship-{number}", "item": "hauler", "amount": "7000", "place": "foundry"} for number in (1, 2)]})
        while len(self.events) < size:
            self.turn()

    def chance(self, part):
        return self.pick.random() < part

    def one(self, rows):
        return self.pick.choice(rows)

    def turn(self):
        roll = self.pick.random()
        if roll < 0.12:
            return self.again()
        kind = self.one(KINDS)
        made = getattr(self, {"yield": "finish"}.get(kind, kind))()
        if made:
            return self.tell(kind, *made)
        return None

    def tell(self, kind, at, data, **own):
        if self.chance(self.pace):
            self.clock += self.pick.randint(1, 9)
        time = max(self.clock - (self.pick.randint(1, 60) if self.chance(0.12) else 0), 0)
        self.serial += 1
        event = {"format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": f"e{self.serial}{self.one(['', '/rent'])}", "kind": kind, "effectiveMs": str(time), "observedMs": None,
                 "admittedMs": str(self.clock), "revision": 1, "corrects": None, "evidence": [] if self.chance(0.1) else [f"r{self.serial}"], "at": at,
                 "data": {**data, **({"basis": self.one(["estimated", "asserted", "allocated"])} if self.chance(0.05) else {})}, **own}
        books, _, held = replay([*self.events, event], US)
        if held:
            self.refused.append((len(self.events), event, held))
        else:
            self.books = books
            self.events.append(event)

    def again(self):
        replaced = {event["corrects"] for event in self.events}
        latest = [event for event in self.events if event["id"] not in replaced and event["kind"] != "void"]
        if not latest:
            return None
        old = self.one(latest)
        own = {"effectiveMs": old["effectiveMs"], "corrects": old["id"], "revision": old["revision"] + 1}
        if self.chance(0.4):
            return self.tell("void", {}, {}, **own)
        data = copy.deepcopy(old["data"])
        spots = [(row, key) for row in rows_of(data) for key in ("amount", "units", "weight") if isinstance(row.get(key), str)]
        for row, key in self.pick.sample(spots, min(len(spots), 2)):
            row[key] = str(max(int(row[key]) + self.pick.randint(-9, 9), 1))
        return self.tell(old["kind"], old["at"], data, **own)

    def late(self):
        known, visit = {}, self.one([1, 1, 80])
        for event in self.events:
            time = int(event["admittedMs"]) + (self.pick.randint(1, 40) if self.chance(0.25) else 0)
            known[event["id"]] = max(-(-time // visit) * visit, known.get(event["corrects"], 0))
        return [{**event, "admittedMs": str(known[event["id"]])} for event in self.events]

    def amount(self):
        return str(self.pick.randint(1, 30) if self.chance(0.4) else self.pick.randint(1, 5000))

    def units(self, most=30):
        return str(self.pick.randint(1, max(most, 1)))

    def name(self, kind):
        if self.chance(0.12) and self.books.lots:
            return self.one(sorted(self.books.lots))
        return f"{kind}-{self.serial}"

    def lots(self, *kinds):
        lots = [(name, lot) for name, lot in sorted(self.books.lots.items()) if lot["as"] in kinds]
        return [name for name, lot in lots if lot["open"] or lot["missing"] and self.chance(0.5) or self.chance(0.03)]

    def some(self, *kinds):
        return self.one(self.lots(*kinds) or [f"{kinds[0]}-0"])

    def around(self, **own):
        out = {"place": self.one(STATIONS), "purpose": self.one(PURPOSES), "actor": self.one(["pilot-1", "pilot-2"]), "party": self.one(OTHERS), **own}
        return {key: value for key, value in out.items() if value and (key in own or not self.chance(0.12))}

    def held(self, kinds=None):
        cells = [cell for cell, amount in self.books.sums.items() if amount > 0 and cell[0].startswith("item:") and cell[1].startswith("held:")]
        return sorted((cell for cell in cells if (self.kind(cell) in kinds if kinds else not cell[LOT])), key=str)

    def kind(self, cell):
        return self.books.lots[cell[LOT]]["as"] if cell[LOT] in self.books.lots else None

    def stored(self, kinds=None, many=1):
        cells = self.held(kinds)
        out = []
        for cell in self.pick.sample(cells, min(len(cells), self.pick.randint(1, many))):
            has = self.books.sums[cell]
            units = has if self.chance(0.3) else self.pick.randint(1, has) if self.chance(0.93) else has + self.pick.randint(1, 5)
            out.append(({"item": cell[0].removeprefix("item:"), "units": str(units)}, {"lot": cell[LOT]} if cell[LOT] else {"place": cell[PLACE]}))
        return out

    def new(self, many=2, priced=False):
        rows = [{"item": self.one(ITEMS), "units": self.units()} for _ in range(self.pick.randint(1, many))]
        way = self.one(["amount", "weight", None]) if len(rows) > 1 else self.one(["amount", None])
        for row in rows:
            if way and (way == "weight" or not priced or self.chance(0.9)):
                row[way] = self.amount()
        return rows

    def till(self, **own):
        return {"place": self.one(TILLS), **own}

    def by(self, words, amount=None, lots=()):
        word = self.one(words)
        row = {"as": word, **({"amount": amount} if amount else {})}
        if word == "cash":
            return {**row, "place": self.one(TILLS)}
        if word == "escrow":
            return {**row, "lot": self.some("bid", "reserve", "job")}
        if word in ("support", "grant", "contributed", "distributed", "recovery", "gain"):
            return row
        due = {"dueMs": str(self.clock + self.pick.randint(1, 99))} if self.chance(0.2) else {}
        return {**row, "lot": self.one(self.owed(MONEY[word]) or [f"bill-{self.serial}"]) if lots else f"bill-{self.serial}", **due}

    def owed(self, account):
        return sorted({cell[LOT] for cell, amount in self.books.sums.items() if amount and code(cell[1]) == account and cell[LOT]})

    def aims(self, many=2, kinds=True):
        rows = []
        for _ in range(self.pick.randint(1, many)):
            lots = self.lots("job", "build", "run", "parcel", "plant", "right")
            if lots and self.chance(0.4):
                rows.append({"to": self.one(lots), **({"as": self.one(["fuel", "fee:toll", "labor"])} if self.chance(0.7) else {})})
            elif self.held() and self.chance(0.15):
                cell = self.one(self.held())
                rows.append({"as": "stock", "item": cell[0].removeprefix("item:"), "place": cell[PLACE]})
            elif kinds and self.chance(0.3):
                rows.append({"as": "kind"})
            else:
                rows.append({"as": self.one(sorted(COST)) + (":more" if self.chance(0.2) else ""), "purpose": self.one(PURPOSES)})
        if len(rows) > 1:
            way = self.one(["weight", "amount", "rest"])
            for row in rows if way == "weight" else rows[:-1]:
                row["weight" if way == "weight" else "amount"] = self.amount() if way == "weight" else self.units(9)
        return rows

    def open(self):
        goods = [{**row, "place": self.one(STATIONS), "amount": self.one([self.amount(), None])} for row in self.new()]
        for row in goods:
            row.pop("weight", None)
        return {}, {"goods": goods, **({"balances": [self.by(["cash", "payable", "receivable", "advance"], self.amount())]} if self.chance(0.5) else {}), "basis": "estimated"}

    def buy(self):
        data = {"goods": self.new(3, self.chance(0.4))}
        if self.chance(0.12):
            data["plant"] = [{"lot": self.name("ship"), "item": "hauler", self.one(["amount", "weight"]): self.amount()}]
        if self.chance(0.1):
            data = {"plant": [{"lot": self.name("ship"), "item": "hauler"}]}
        rows = data.get("goods", []) + data.get("plant", [])
        price = sum(int(row.get("amount", 0)) for row in rows) + (self.pick.randint(1, 900) if any("amount" not in row for row in rows) and self.chance(0.9) else 0)
        if self.chance(0.4):
            data["charges"] = [{"as": self.one(["fee", "tax", "freight:sea"]), "amount": self.units(50)} for _ in range(self.pick.randint(1, 2))]
            price += sum(int(row["amount"]) for row in data["charges"])
        if self.chance(0.12):
            data["give"] = [{**row, **hold} for row, hold in self.stored(None, 2)] or [{"lot": "ship-1"}]
        if self.chance(0.1):
            data["back"] = [self.by(["cash", "receivable"], self.units(20))]
            price += int(data["back"][0]["amount"])
        if self.chance(0.95) or "give" not in data:
            data["by"] = [self.by(["cash", "cash", "cash", "payable", "escrow", "advance"], str(price), True)]
            if self.chance(0.15) and price > 1:
                data["by"] = [self.by(["cash", "payable"], str(price // 2 or 1)), self.by(["cash", "deposit"], str(price - (price // 2 or 1)))]
        if self.chance(0.1):
            data["to"] = self.one([{"lot": self.some("job", "run", "reserve", "plant")}, {"place": self.one(STATIONS)}])
        at = self.around(**({"lot": self.some("bid", "contract")} if self.chance(0.3) else {}))
        return {**at, **({"party": "pilot-1"} if self.chance(0.02) else {})}, data

    def gain(self):
        how, rows = self.one(["mined", "salvaged", "looted", "given", "contributed"]), self.new()
        for row in rows:
            row.pop("weight", None)
            if how != "contributed":
                row.pop("amount", None)
                row.update({"amount": None} if self.chance(0.3) else {})
        plant = {"plant": [{"lot": self.name("ship"), "item": "hauler", "amount": self.amount()}]} if how == "contributed" and self.chance(0.4) else {}
        return self.around(), {"how": how, "goods": rows, **plant, **({"to": {"place": self.one(STATIONS)}} if self.chance(0.3) else {})}

    def collect(self):
        if self.chance(0.2):
            return {"lot": self.some("claim"), "party": "bank"}, {"from": [{"as": "recovery"}], "to": [self.by(["cash"], self.amount())]}
        words = ["receivable", "lent", "borrowed", "support", "grant", "contributed", "recovery", "unearned", "deposit", "advance"]
        return self.around(), {"from": [self.by(words, None, True)], "to": [self.by(["cash"], self.amount())]}

    def pay(self):
        words = ["payable", "borrowed", "interest", "tax", "declared", "deposit", "lent", "advance", "right", "unearned", "provision"]
        rows = [self.by(words, None, True)]
        if self.chance(0.2):
            rows = [{**self.by(words, None, True), "weight": self.units(9)} for _ in range(2)]
        return self.around(), {"from": [self.by(["cash", "cash", "escrow"], self.amount())], "to": rows}

    def apply(self):
        words = ["payable", "receivable", "borrowed", "declared", "distributed", "provision", "support", "deposit", "unearned", "recovery"]
        return self.around(), {"from": [self.by(words, self.amount(), True)], "to": [self.by(words, None, True)]}

    def begin(self):
        kind = self.one([*LOTS, "job", "run", "run", "parcel", "unresolved", "unresolved", "custody"])
        at, data = self.around(lot=self.name(kind)), {"as": kind}
        if kind in ("job", "build", "run", "parcel", "ask", "reserve", "unresolved") and self.chance(0.7):
            rows = self.stored(("plant", "custody", "run") if self.chance(0.1) else None, 2)
            data["goods"] = [{**row, **hold} for row, hold in rows] if self.chance(0.5) or len(rows) != 1 else [rows[0][0]]
            if data["goods"] and rows and "place" not in data["goods"][0]:
                data["from"] = rows[0][1]
            if not rows:
                return None
        if kind == "custody":
            data["goods"] = [{"item": self.one(["medicine", "ore"]), "units": self.units()} for _ in range(self.pick.randint(1, 2))]
        if kind == "plant":
            rows = self.stored()
            data["goods"] = [{**rows[0][0], **rows[0][1], "units": "1"}] if rows else [{"item": "ore", "units": "1", "place": "foundry"}]
        if kind in ("right", "prepaid", "bid", "reserve", "unresolved", "claim") and (self.chance(0.8) or kind in ("right", "prepaid")):
            data["cash"] = [self.till(amount=self.amount())]
        if kind in ("right", "prepaid", "contract", "job") and self.chance(0.7):
            data["dueMs"] = str(self.clock + self.pick.randint(0, 200))
        if kind in ("job", "build", "run") and self.chance(0.6):
            data["with"] = self.some("plant")
        if kind in ("job", "build") and self.chance(0.5):
            data |= {"makes": [{"item": self.one(ITEMS), "units": self.units()}], **({"recipe": "plate-from-ore"} if self.chance(0.5) else {})}
        for term in ("committed", "promised", "claimed", "exposed"):
            if self.chance(0.5 if kind in ("contract", "claim") else 0.1):
                data[term] = self.amount()
        return at, data

    def amend(self):
        if self.chance(0.3):
            claims = sorted({(cell[LOT], cell[PARTY]) for cell, amount in self.books.sums.items() if amount and cell[LOT] and code(cell[1]) in CLAIMS}, key=str)
            if claims:
                name, party = self.one(claims)
                return {"lot": name, **({"party": party} if party and self.chance(0.5) else {})}, {"dueMs": str(self.clock + self.pick.randint(0, 99))}
        lots = self.lots(*LOTS) or ["job-0"]
        name = self.one(lots)
        data = {self.one(["committed", "promised", "claimed", "exposed", "dueMs"]): self.amount()}
        if self.books.kind(name) in ("job", "build") and self.chance(0.6):
            data = {"makes": [{"item": item, "units": self.units()} for item in self.pick.sample(ITEMS, 2)]}
        return {"lot": name}, data

    def move(self):
        roll = self.pick.random()
        if roll < 0.2:
            return {"actor": "pilot-1"}, {"cash": [self.till(amount=self.amount())], "to": {"place": self.one(TILLS)}}
        if roll < 0.35:
            return self.around(), {"plant": [{"lot": self.some("plant")}], "to": {"place": self.one(STATIONS)}}
        rows = self.stored(self.one([None, None, ("plant", "custody"), ("reserve", "ask", "run", "unresolved")]))
        if not rows:
            return None
        row, hold = rows[0]
        lots = self.lots("plant", "reserve", "run", "custody", "job")
        goal = {"lot": self.one(lots)} if lots and self.chance(0.5) else {"place": self.one(STATIONS)}
        return self.around(), {"goods": [row], "from": hold, "to": goal}

    def use(self):
        rows = self.stored(self.one([None, None, None, ("job", "build", "run", "plant")]), 2)
        if not rows:
            return None
        into = self.aims(kinds=False)
        for row in into:
            row.update({"weight": row.pop("amount", row.get("weight", self.units(9)))} if len(into) > 1 else {})
        return self.around(), {"goods": [{**row, **hold} for row, hold in rows], "into": into}

    def spend(self):
        into = self.aims(3, False)
        rest = any("amount" not in row for row in into)
        price = sum(int(row.get("amount", 0)) for row in into) + (self.pick.randint(1, 900) if rest else 0)
        data = {"by": [self.by(["cash", "cash", "cash", "payable", "interest", "escrow", "advance"], str(price))], "into": into}
        if self.chance(0.1):
            data["back"] = [self.by(["cash"], self.units(9))]
            data["by"][0]["amount"] = str(price + int(data["back"][0]["amount"]))
        lots = self.lots("right", "prepaid")
        if lots and self.chance(0.35):
            name = self.one(lots)
            data = {"by": [{"as": "right" if self.books.lots[name]["as"] == "right" else "advance", "lot": name}], "into": [{"as": "fee"}]}
        at = self.around(**({"lot": self.some(*LOTS)} if self.chance(0.2) else {}))
        if self.chance(0.4) and LOTS.get(self.books.kind(at.get("lot")), LOTS["bid"])[2]:
            data.pop("into")
        return at, data

    def work(self):
        ships = self.lots("plant")
        rows = [{"as": self.one(["work", "travel", "wait", "idle", "offline"]), "amount": self.amount(), **({"lot": self.one(ships)} if ships and self.chance(0.7) else {})}]
        return {"purpose": self.one(PURPOSES), "actor": "pilot-1"}, {"time": rows, **({"spent": [{"unit": "tokens", "amount": self.amount()}]} if self.chance(0.3) else {})}

    def achieve(self):
        return self.around(), {"results": [{"metric": "guests", "amount": self.units()}]}

    def post(self):
        rows = [{"unit": "share:lantern", "amount": self.units(), "from": {"account": "holder:outstanding", "lot": "lantern"}, "to": {"account": "holder:register", "lot": "lantern", "party": "pilot-1"}},
                {"unit": "cr", "amount": self.amount(), "from": {"account": "asset:cash", "place": "treasury"}, "to": {"account": "expense:other"}, "basis": "estimated"},
                {"unit": "item:ore", "amount": self.units(9), "from": {"account": "held:free", "place": "foundry"}, "to": {"account": "out:used"}}]
        return {}, {"moves": [self.one(rows)]}

    def finish(self):
        lots = self.lots("job", "build", "run", "parcel", *(["plant"] if self.chance(0.1) else []))
        if not lots:
            return None
        name = self.one(lots)
        kind, own = self.books.lots[name]["as"], self.books.lots[name]["at"]
        inside = [cell for cell in self.held((kind,)) if cell[LOT] == name]
        at = {key: value for key, value in {"lot": name, "place": own["place"] or self.one(STATIONS), "purpose": own["purpose"]}.items() if value}
        data = {"to": {"place": self.one(STATIONS)}}
        if kind in ("run", "parcel") and inside and self.chance(0.6):
            data |= {"how": "landed", "goods": [{"item": cell[0].removeprefix("item:"), "units": str(self.books.sums[cell])} for cell in inside]}
        else:
            data["goods"] = self.new()
            for row in data["goods"]:
                row.pop("amount", None)
            if self.chance(0.25):
                self.one([data, *data["goods"]])["how"] = self.one(["made", "mined", "looted", "given"])
            if inside and kind != "plant":
                data["used"] = [{"item": cell[0].removeprefix("item:"), "units": str(self.books.sums[cell])} for cell in inside]
        if kind == "build" and self.chance(0.6):
            data |= {"plant": [{"lot": self.name("ship"), "item": "hauler"}]}
            data.pop("goods")
        way = self.pick.random()
        if way < 0.55 or kind == "plant":
            data["final"] = True
        elif way < 0.85:
            data["left"] = self.units()
        if self.chance(0.2):
            data["into"] = [{"as": self.one(["waste", "kind", "disposal"]), self.one(["amount", "weight"]): self.units(9)}]
            if "weight" in data["into"][0]:
                for row in data.get("goods", []) + data.get("plant", []):
                    row.setdefault("weight", self.units(9))
        return at, data

    def sell(self):
        rows = self.stored(self.one([None, None, None, ("ask", "run", "unresolved")]), 2)
        if not rows:
            return None
        lots = {hold.get("lot") for _, hold in rows}
        data = {"goods": [{**row, **hold} for row, hold in rows], "by": [self.by(["cash", "cash", "cash", "receivable", "unearned", "escrow"], None)]}
        if self.chance(0.12):
            data["plant"] = [{"lot": self.some("plant")}]
        if self.chance(0.2):
            data["services"] = [{"as": self.one(["repair", "berth", *INCOME])}]
        parts = data["goods"] + data.get("plant", []) + data.get("services", [])
        way = self.one(["amount", "weight"]) if len(parts) > 1 else self.one(["amount", "total"])
        for row in parts if way != "total" else []:
            row[way] = self.amount()
        if way != "amount":
            data[self.one(["total", "by"])] = self.amount()
            if data["by"].__class__ is str:
                data["by"] = [self.by(["cash", "receivable"], data["by"])]
        if self.chance(0.3):
            data["charges"] = [{"as": "fee", "amount": self.units(9)}, *([{"as": "tax", "amount": self.units(9)}] if self.chance(0.3) else [])]
        if len(lots) == 1 and None not in lots and self.chance(0.5):
            data["from"] = {"lot": lots.pop()}
            for row in data["goods"]:
                row.pop("lot")
        return self.around(**({"lot": self.some("contract", "ask")} if self.chance(0.3) else {})), data

    def earn(self):
        rows = [{"as": self.one(["repair", "berth", "mission", *INCOME]), "amount": self.amount()} for _ in range(self.pick.randint(1, 2))]
        return self.around(), {"services": rows, "by": [self.by(["cash", "receivable", "unearned", "deposit"], None, True)]}

    def lose(self):
        data = {"cause": self.one(["raid", "fire"])}
        rows = self.stored(self.one([None, ("run", "custody", "parcel", "job")]))
        if rows and self.chance(0.7):
            data["goods"] = [{**rows[0][0], **rows[0][1]}]
        if self.chance(0.3):
            data["plant"] = [{"lot": self.some("plant")}]
        if len(data) == 1:
            data["cash"] = [self.till(amount=self.units(99))]
        return self.around(), data

    def close(self):
        lots = self.lots(*LOTS)
        if not lots:
            return None
        kinds = self.one([("plant",), ("job", "build", "run", "parcel"), ("bid", "ask", "reserve", "claim", "contract"), ("custody", "unresolved", "right", "prepaid")])
        name = self.one([name for name in lots if self.books.lots[name]["as"] in kinds and not (kinds == ("plant",) and self.chance(0.8))] or lots)
        cost, data = LOTS[self.books.lots[name]["as"]][2], {}
        if self.chance(0.9) and self.books.of(name, "held:"):
            data["to"] = {"place": self.one(STATIONS)}
        if self.chance(0.95) and self.books.of(name, "asset:restricted"):
            data["cash"] = [self.till()]
        if cost and self.books.of(name, code(cost)) and self.chance(0.95 if self.books.lots[name]["as"] != "plant" else 0.5):
            data["into"] = self.aims()
        return {"lot": name, "purpose": self.one(PURPOSES)}, data

    def impair(self):
        rows = self.stored()
        if self.chance(0.3):
            return self.around(), {"plant": [{"lot": self.some("plant"), "amount": self.units(99)}]}
        if self.chance(0.2) and self.owed("asset:receivable"):
            return {}, {"claims": [{"as": "receivable", "lot": self.one(self.owed("asset:receivable")), "party": self.one(OTHERS), "amount": self.units(9)}]}
        return (self.around(), {"cause": "price", "goods": [{**rows[0][0], **rows[0][1], "amount": self.units(9)}]}) if rows else None

    def gap(self):
        how = self.one(["found", "missing", "given-up", "given-up"])
        ships = [name for name in sorted(self.books.lots) if self.books.lots[name]["as"] == "plant"]
        if self.chance(0.25) and ships:
            return self.around(), {"how": how, "plant": [{"lot": self.one(ships), "item": "hauler"}]}
        if self.chance(0.4):
            till = {"lot": self.some("bid", "reserve", "unresolved")} if self.chance(0.2) else self.till()
            return {"purpose": self.one(PURPOSES)}, {"how": how, "cash": [{**till, "amount": None if how == "given-up" else self.units(99)}]}
        gone = sorted({(cell[LOT] or "", cell[PLACE], cell[0].removeprefix("item:")) for cell, amount in self.books.sums.items() if amount and cell[1] == "out:missing" and cell[0].startswith("item:")})
        if how == "given-up" and gone:
            lot, place, item = self.one(gone)
            return {"place": place, "purpose": self.one(PURPOSES)}, {"how": how, "goods": [{"item": item, "units": None, **({"lot": lot} if lot else {})}]}
        rows = self.stored(self.one([None, None, ("plant", "job", "run", "reserve", "unresolved", "custody")]))
        return (self.around(), {"how": how, "goods": [{**rows[0][0], **rows[0][1], **({"units": None} if how == "given-up" else {})}]}) if rows else None

    def count(self):
        near = lambda has: None if self.chance(0.05) else str(max(has + (self.pick.randint(-6, 6) if self.chance(0.6) else 0), 0))
        data = {}
        cells = self.held() if self.chance(0.7) else self.held(("plant", "custody", "reserve", "run"))
        if cells and self.chance(0.75):
            data["goods"] = []
            for cell in self.pick.sample(cells, min(len(cells), self.pick.randint(1, 3))):
                ship = self.kind(cell) == "plant" and self.books.lots[cell[LOT]]["at"]["item"] == cell[0].removeprefix("item:")
                seen = self.one(["0", "1", "1", None]) if ship else near(self.books.sums[cell])
                where = {"lot": cell[LOT], **({"place": self.one(STATIONS)} if ship and self.chance(0.4) else {})} if cell[LOT] else {"place": cell[PLACE]}
                data["goods"].append({"item": cell[0].removeprefix("item:"), "units": seen, **where})
        missing = [name for name, lot in self.books.lots.items() if lot["missing"]]
        if missing and self.chance(0.3):
            data["goods"] = [{"item": self.books.lots[self.one(missing)]["at"]["item"], "units": self.one(["0", "1"]), "lot": self.one(missing)}]
        if not data or self.chance(0.4):
            place = self.one(TILLS)
            data["cash"] = [{"place": place, "amount": near(self.books.sums[self.books.money("asset:cash", {"place": place})])}]
        return {}, data


def rows_of(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from rows_of(child)
    if isinstance(value, list):
        for child in value:
            yield from rows_of(child)
