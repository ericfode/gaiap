"""Tells what every fact did as gaiap events, one fact after the other, with a small shadow of the books."""
import collections

from export import Fact, centi, need
from fleet import Fleet
from pairs import add, cell, line, pairs
from scene import Gap, Lot, Scene

HOUR = 3_600_000
MARKET = ("sell", "buy")
FUELED = "fuel from another ship"


class Story:
    def __init__(self, export, now):
        self.export, self.now = export, now
        self.events, self.lots, self.jobs, self.gaps, self.joined = {}, {}, collections.OrderedDict(), {}, {}
        self.free, self.ahead, self.marks, self.notes = (collections.Counter() for _ in range(4))
        self.gifts, self.travels, self.doubted, self.counted = collections.defaultdict(list), [], {}, set()
        self.heard, self.hears, self.inside = collections.Counter(), 0, []
        self.fleet = Fleet(self)
        self.facts = sorted(export.facts.values(), key=Fact.order)
        self.fresh = not any(int(row["before_scaled"]) for row in export.tables["balances"] if row["account_id"].startswith("asset:pilot_wallet:"))
        self.begin = export.start + HOUR if self.fresh else export.start
        self.pairs = {}
        for fact in self.facts:
            legs = [leg for known, leg in fact.legs if known is None or known <= now]
            self.pairs[fact.id] = pairs(export.register, fact, legs, self.marks)
        self.open()
        self.between()
        looks = collections.deque(export.looks)
        for fact in self.facts:
            while looks and looks[0].at < fact.at:
                self.count(looks.popleft())
            for where, unit, amount, received in self.gifts[fact.id]:
                self.hears = received
                self.shift(where, unit, amount)
            self.hears = fact.received
            self.tell(fact)
        for look in looks:
            self.count(look)
        self.fleet.expire(min(export.end, export.snapshot))

    def put(self, fact, slot, kind, data, at=None, rests=(), effective=None, observed=None, known=0):
        id, number = f"{fact.id}/{slot}", 2
        while id in self.events:
            id, number = f"{fact.id}/{slot}/{number}", number + 1
        evidence = sorted({one.evidence for one in (fact, *rests) if one.evidence})
        self.events[id] = {
            "kind": kind, "effectiveMs": fact.at if effective is None else effective,
            "observedMs": (fact.seen_at if observed is None else observed) if evidence else None, "evidence": evidence,
            "at": {key: value for key, value in (at or {}).items() if value is not None}, "data": data,
            "known": max(known, *(one.received for one in (fact, *rests)))}
        return id

    def at(self, account, unit, fact, pilot, incoming=True):
        leg = {"account_id": account, "unit": unit, "pilot_id": pilot, "base_id": fact.place, "amount": 1 if incoming else -1,
               "group_id": fact.id, "line_no": 0}
        return cell(self.export.register, fact, leg)

    def shift(self, where, unit, amount):
        if where.role in ("escrow", "goods") and where.lot:
            self.lots[where.lot].holds[unit] += amount
        elif where.role in ("cash", "goods"):
            self.free[where.place, unit] += amount
            self.heard[where.place] = max(self.heard[where.place], self.hears)

    def early(self, where, unit, amount):
        self.ahead[where.key, unit] += amount

    def explained(self, where, unit, amount):
        ahead = self.ahead[where.key, unit]
        part = max(min(amount, ahead), 0) if amount > 0 else min(max(amount, ahead), 0)
        self.ahead[where.key, unit] -= part
        return amount - part

    def tell(self, fact):
        if fact.id.startswith("station-storage:"):
            self.counted.add(fact.id.split(":", 1)[1].rsplit(":", 2)[0])
        left, boarded = self.fleet.board(fact)
        told = [pair._replace(source=self.fleet.fitted(pair.source, boarded), sink=self.fleet.fitted(pair.sink, left)) for pair in self.unloaded(fact)]
        for pair in told:
            for where, way in ((pair.sink, 1), (pair.source, -1)):
                if where.early:
                    self.early(where, pair.unit, way * pair.amount)
        told = [pair for pair in told if pair.source.key != pair.sink.key]
        orders = list(dict.fromkeys(pair.order for pair in told if pair.order))
        scenes = collections.OrderedDict()
        for pair in told:
            scenes.setdefault(pair.order or (orders[0] if len(orders) == 1 else None), []).append(pair)
        if fact.sunk and not scenes:
            scenes[fact.event.get("order_id")] = []
        for order, part in scenes.items():
            Scene(self, fact, order, part).tell()
        if not told and "spacemolt_facility/job_cancel" in fact.causes:
            job = self.jobs.get(f"job:{fact.named('job_id')}")
            if job:
                Scene(self, fact, job.order, []).call_off(job, job.source, job.purse, True)

    def shown(self, look):
        return Fact(look.id, look.at, self.export.received.get(look.id, self.export.snapshot), look.id)

    def count(self, look):
        data, opens = {}, {}
        for place, seen in look.places.items():
            first = self.fresh and look.at <= self.begin and place not in self.counted
            self.counted.add(place)
            ours = collections.Counter(seen)
            for lot in self.lots.values():
                if lot.begins == "custody" and lot.place == place:
                    ours.subtract(lot.holds)
            booked = {unit for (where, unit), amount in self.free.items() if where == place and amount}
            for unit in sorted({*seen, *booked} - {unit for where, unit, start, end in self.travels if where == place and start <= look.at < end}):
                if ours[unit] < 0:
                    self.notes["goods of others were not seen where they should be"] += 1
                units = max(ours[unit], 0)
                add(data, unit, line(unit, units, {"place": place}))
                if first and unit != "cr" and units > max(self.free[place, unit], 0):
                    add(opens, unit, line(unit, units - max(self.free[place, unit], 0), {"place": place}, amount=None))
                    self.free[place, unit] = units
                if units != self.free[place, unit]:
                    self.doubted.setdefault(place, look.at)
        if opens:
            self.put(self.shown(look), "open", "open", opens, effective=self.export.start)
        if data:
            self.put(self.shown(look), "count", "count", data, known=max(self.heard[place] for place in look.places))

    def vouched(self):
        first = {}
        for look in self.export.looks:
            for place in look.places:
                first.setdefault(place, look)
        return {place: look for place, look in first.items() if look.at < self.doubted.get(place, look.at + 1)}

    def unloaded(self, fact):
        stored = collections.Counter({f"item:{one['item_id']}": int(one["quantity"]) for one in fact.proven("cargo_to_storage") or []})
        for pair in filter(None, self.pairs[fact.id]):
            part = min(pair.amount, stored[pair.unit]) if (pair.sink.lot or "").startswith("fitted:") else 0
            if part:
                stored[pair.unit] -= part
                locker = self.at(f"stock:pilot_storage:{fact.pilot}:{fact.place}:{pair.unit[5:]}", pair.unit, fact, fact.pilot)
                locker.early = True
                yield pair._replace(amount=part, sink=locker)
            if pair.amount > part:
                yield pair._replace(amount=pair.amount - part)

    def stand(self, fact, parts, pilot=None, when=None, look=None):
        opens, lots = collections.defaultdict(list), collections.OrderedDict()
        for where, unit, amount in parts:
            amount -= self.ahead.pop((where.key, unit), 0)
            if amount < 0 and where.role != "claim":
                self.strange(fact, "missing", [(where, unit, -amount, None)], {})
            elif amount and where.role == "claim":
                opens["balances"].append({"as": where.row["as"], "lot": where.lot, "party": where.row["party"], "amount": str(abs(amount))})
            elif amount and where.role == "plant":
                opens["plant"].append({"lot": where.lot, "item": where.lot.split(":")[0], "place": where.place or where.lot.split(":")[1], "amount": str(amount)})
                self.lots[where.lot] = Lot("plant", where.place)
            elif amount:
                place = where.place or ("treasury" if unit == "cr" else "elsewhere")
                if unit == "cr":
                    opens["balances"].append({"as": "cash", "place": place, "amount": str(amount)})
                else:
                    opens["goods"].append({"item": unit[5:], "units": str(amount), "place": place, "amount": None})
                if where.lot:
                    lots.setdefault(where.lot, (where, []))[1].append((place, unit, amount))
                else:
                    self.shift(where, unit, amount)
        if pilot is None:
            asserted = all(where.row.get("basis") == "asserted" for where, _, _ in parts)
            basis = {"basis": "asserted"} if asserted else {}
            if opens and look:
                self.put(fact, f"open/{look.id}", "open", opens, rests=[self.shown(look)], effective=self.export.start, observed=look.at)
            elif opens:
                self.put(fact, "open", "open", {**opens, **basis}, effective=self.export.start)
        else:
            who = {"party": pilot, "actor": pilot}
            if opens["goods"]:
                self.put(fact, "gain", "gain", {"how": "contributed", "goods": opens["goods"]}, who, effective=when)
            if opens["balances"]:
                need(all(one["as"] == "cash" for one in opens["balances"]), f"{fact.id}: a pilot brings more than cash and goods")
                self.put(fact, "collect", "collect", {"from": [{"as": "contributed", "party": pilot}], "to": opens["balances"]}, who, effective=when)
        for where, held in lots.values():
            self.enter(fact, where, held, {}, effective=self.export.start if pilot is None else when)

    def enter(self, fact, where, held, at, party=None, **clocks):
        lot, begins, rest = where.lot, where.row["begins"], held
        if lot not in self.lots:
            need(held or begins != "plant", f"{fact.id}: something leaves {lot}, and nobody put it there")
            first, rest = self.launched(*held) if begins == "plant" else (held, [])
            self.lots[lot] = Lot(begins, where.place, party)
            self.put(fact, f"begin/{lot}", "begin", {"as": begins, **self.lines(first)}, {**at, "lot": lot, "place": where.place, "party": party}, **clocks)
        if rest:
            self.put(fact, f"into/{lot}", "move", {**self.lines(rest), "to": {"lot": lot}}, at, **clocks)
        for _, unit, amount in held:
            self.shift(where, unit, amount)

    @staticmethod
    def launched(first, *others):
        place, unit, amount = first
        return [(place, unit, 1)], [*([(place, unit, amount - 1)] if amount > 1 else []), *others]

    @staticmethod
    def lines(held):
        data = {}
        for place, unit, amount in held:
            add(data, unit, line(unit, amount, {"place": place}))
        return data

    def entrust(self, fact, lot, place, party, goods, terms, at):
        data = {"as": "custody", "goods": [{"item": unit[5:], "units": str(units)} for unit, units in goods]}
        data |= {name: str(amount) for name, amount in terms.items() if amount}
        self.lots[lot] = Lot("custody", place, party)
        self.lots[lot].holds.update(dict(goods))
        self.put(fact, f"begin/{lot}", "begin", data, {**at, "lot": lot, "place": place, "party": party})

    def strange(self, fact, how, parts, at):
        data, roots = {"how": how}, []
        for where, unit, amount, root in parts:
            rest = abs(self.explained(where, unit, amount if how == "found" else -amount))
            if not rest:
                continue
            if where.lot and where.lot not in self.lots:
                self.enter(fact, where, [], at)
            add(data, unit, line(unit, rest, where.hold))
            roots.append((root, where, unit, rest))
            self.doubted.setdefault(where.place, fact.at)
            self.shift(where, unit, rest if how == "found" else -rest)
        if roots:
            id = self.put(fact, how, "gap", data, at)
            for root, where, unit, rest in roots:
                self.gaps[root] = Gap(id, how, where, unit, rest)

    def open(self):
        export, start = self.export, Fact("opening", self.export.start, self.export.start)
        parts, guests = [], collections.Counter()
        for row in export.tables["balances"]:
            amount, unit = int(row["before_scaled"]), row["unit"]
            if not amount or unit in ("usd", "tokens"):
                continue
            leg = {"account_id": row["account_id"], "unit": unit, "pilot_id": "before", "base_id": "elsewhere", "amount": 1, "group_id": "", "line_no": 0}
            where = cell(export.register, start, leg)
            if where.role == "guest":
                guests[unit] -= amount
            elif where.role == "between" or (where.role == "plant" and unit != "cr") or (amount < 0 and where.row.get("begins") == "plant"):
                self.notes[f"{row['account_id']} held {amount} before the books"] += 1
            elif where.role == "plant":
                where.place = row["account_id"].split(":")[3] if row["account_id"].count(":") > 2 else "elsewhere"
                where.lot = where.lot if where.row["lot"] == "station:{base}" else f"{where.lot.split(':')[0]}:{where.place}:before"
                parts.append((where, unit, amount))
            elif where.role not in ("cause", "estimate"):
                parts.append((where, unit, amount))
        parts, custody = self.lent(self.merged(parts), guests)
        looks = collections.OrderedDict()
        for part in self.roots(start, parts):
            look = None if part[0].lot else export.vouched.get(part[0].place)
            looks.setdefault(look and look.id, (look, []))[1].append(part)
        for look, some in looks.values():
            self.stand(start, some, look=look)
        for place, unit, units in custody:
            self.entrust(start, f"custody:{place}:{unit[5:]}", place, None, [(unit, units)], {}, {})

    @staticmethod
    def merged(parts):
        sums = collections.OrderedDict()
        for where, unit, amount in parts:
            old = sums.get((where.key, unit), (where, unit, 0))
            sums[where.key, unit] = (where, unit, old[2] + amount)
        return [one for one in sums.values() if one[2]]

    @staticmethod
    def lent(parts, guests):
        custody, own = [], []
        for where, unit, amount in parts:
            part = min(amount, guests[unit]) if (where.place or "").startswith("hold:") else 0
            if part > 0:
                guests[unit] -= part
                custody.append((where.place, unit, part))
            own.append((where, unit, amount - max(part, 0)))
        return [one for one in own if one[2]], custody

    def roots(self, start, parts):
        inside = {leg["group_id"] for fact in self.facts for _, leg in fact.legs}
        asked = collections.Counter()
        for fact in self.facts:
            for known, leg in fact.legs:
                if leg.get("suspense_root_id") and (known is None or known <= self.now):
                    asked[leg["suspense_root_id"]] += abs(leg["amount"])
        for row in self.export.tables["suspense_roots"]:
            amount = asked[row["root_id"]]
            if row["source_group_id"] in inside or not amount:
                continue
            account = f"asset:pilot_wallet:{row['scope_key']}" if row["scope_kind"] == "pilot" else "asset:faction_treasury"
            where = self.at(account, "cr", start, None)
            how, sign = ("missing", 1) if row["direction"] == "expense" else ("found", -1)
            parts = self.merged([*parts, (where, "cr", sign * amount)])
            self.shift(where, "cr", -sign * amount)
            id = self.put(start, f"{how}/{row['source_group_id'].replace('|', '/')}", "gap", {"how": how, "cash": [line("cr", amount, where.hold)]})
            self.gaps[row["root_id"]] = Gap(id, how, where, "cr", amount)
        return parts

    def between(self):
        gives, gets, pilots = collections.defaultdict(list), [], self.export.pilots
        for fact in self.facts:
            ours = fact.other() in pilots
            fueled = pilots.get(fact.args.get("target")) if "spacemolt/refuel" in fact.causes else None
            for at, pair in enumerate(self.pairs[fact.id]):
                left = None if pair.sink.held else Scene.word(fact, pair.sink, "out")
                came = None if pair.source.held else Scene.word(fact, pair.source, "in")
                if pair.sink.role == "between" or pair.source.held and (ours and left in MARKET or fueled and left == "missing"):
                    other = fact.other("target")
                    gives[pair.unit, pair.amount].append((fact, at, pair, pilots.get(other, other)))
                if pair.source.role == "between" or pair.sink.held and (ours and came in MARKET):
                    other = fact.other("senderId", "sender")
                    gets.append((fact, at, pair, pilots.get(other, other)))
                elif came == "found" and pair.unit == "item:fuel" and pair.sink.held:
                    gets.append((fact, at, pair, FUELED))
        moves = collections.OrderedDict()
        for get in gets:
            taker = get[2].pilot or get[0].pilot
            for give in gives[get[2].unit, get[2].amount]:
                giver = give[2].pilot or give[0].pilot
                known = give[3] == taker and give[0].at <= get[0].at if get[3] == FUELED else get[3] in (None, giver) and give[3] in (None, taker)
                if giver != taker and known:
                    gives[get[2].unit, get[2].amount].remove(give)
                    moves.setdefault((give[0].id, get[0].id, get[2].sink.key), []).append((give, get))
                    break
        for couples in moves.values():
            (giver, _, _, _), (taker, _, first, _) = couples[0]
            data, moved, received = {}, self.gifts[min(giver, taker, key=Fact.order).id], max(giver.received, taker.received)
            for (one, i, gave, _), (two, k, got, _) in couples:
                self.pairs[one.id][i] = self.pairs[two.id][k] = None
                add(data, gave.unit, line(gave.unit, gave.amount, gave.source.hold))
                moved += [(gave.source, gave.unit, -gave.amount, received), (got.sink, got.unit, got.amount, received)]
            data["to"] = first.sink.hold
            clocks = {"effective": min(giver.at, taker.at), "observed": max(giver.seen_at, taker.seen_at)}
            for (one, _, gave, _), (two, _, got, _) in couples:
                self.travels += [(gave.source.place, gave.unit, clocks["effective"], one.at), (got.sink.place, got.unit, clocks["effective"], two.at)]
            id = self.put(giver, f"give/{taker.id}", "move", data, {"actor": giver.pilot}, [taker], **clocks)
            paid = sum(gave.amount for (_, _, gave, _), _ in couples if gave.unit == "cr" and not gave.sink.held)
            if paid:
                self.inside.append({"event": id, "place": giver.place, "amount": str(paid)})

    def party(self, fact, trade=False):
        named = fact.other()
        if named is None:
            return "unknown" if trade else None
        return None if named in self.export.pilots else named

    @staticmethod
    def stated(fact, name):
        return centi(fact.named(name) or 0)
