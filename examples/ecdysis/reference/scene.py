"""Tells what one fact did for one order. The words come from accounts.json."""
import collections

from export import centi, need
from pairs import Pair, add, line

TICK = 10_000
SHIP_LOST = {"ship_lost", "spacemolt/self_destruct", "spacemolt_battle/self_destruct"}
ON_BOARD = ("fitted", "bay", "field")
STAYS = ("bid", "ask", "reserve")


class Lot:
    def __init__(self, begins, place=None, party=None):
        self.begins, self.place, self.party, self.holds = begins, place, party, collections.Counter()


class Gap:
    def __init__(self, id, how, where, unit, left):
        self.id, self.how, self.where, self.unit, self.left = id, how, where, unit, left


class Job:
    def __init__(self, order, base, expected, inputs, cash, source, purse):
        self.order, self.base, self.expected, self.inputs, self.cash = order, base, expected, inputs, cash
        self.source, self.purse = source, purse


class Scene:
    def __init__(self, story, fact, order, told):
        self.story, self.fact, self.order = story, fact, order
        self.pilot = next((pair.pilot for pair in told if pair.pilot), None)
        self.base = next((pair.base for pair in told if pair.base), None) or fact.place
        self.passes, self.words = [], collections.defaultdict(list)
        for pair in told:
            source, sink = pair.source, pair.sink
            if source.role == "guest":
                self.words["accept"].append((pair, sink))
            elif sink.role == "guest":
                self.words["guest"].append((pair, source))
            elif source.role == "between":
                self.words["received"].append((pair, sink))
            elif sink.role == "between":
                self.words["given"].append((pair, source))
            elif source.held and sink.held:
                self.passes.append(pair)
            elif sink.held:
                self.words[self.word(fact, source, "in")].append((pair, sink))
            elif source.held:
                self.words[self.word(fact, sink, "out")].append((pair, source))
            else:
                self.words["charge"].append((pair, sink))

    @staticmethod
    def word(fact, cause, way):
        for case in cause.row.get("when", []):
            if fact.causes & set(case["causes"]):
                return case[way]
        return cause.row[way]

    def tell(self):
        self.first()
        self.orders()
        self.custody()
        self.work()
        self.trades()
        self.gifts()
        self.passed()
        self.plain()
        for how in ("found", "missing"):
            parts = [(where, pair.unit, pair.amount, (pair.source if how == "found" else pair.sink).root) for pair, where in self.words.pop(how, [])]
            self.story.strange(self.fact, how, parts, self.dims())
        left = sorted(word for word, parts in self.words.items() if parts)
        need(not left, f"{self.fact.id}: nobody handles {', '.join(left)}")

    def dims(self, **more):
        return {"place": self.base, "purpose": self.order, "actor": self.pilot or self.fact.pilot, **more}

    def put(self, slot, kind, data, **more):
        return self.story.put(self.fact, slot, kind, data, self.dims(**more))

    def split(self, word):
        parts = self.words.pop(word, [])
        return [part for part in parts if part[0].unit != "cr"], [part for part in parts if part[0].unit == "cr"]

    def goods(self, parts, way, **more):
        lines = []
        for pair, where in parts:
            self.story.shift(where, pair.unit, way * pair.amount)
            lines.append(line(pair.unit, pair.amount, where.hold, **more))
        return lines

    def weighed(self, lines):
        if len(lines) > 1:
            self.story.notes["a price shared by units over several items"] += 1
            return [{**one, "weight": one["units"]} for one in lines]
        return lines

    def money(self, parts, way):
        sums = collections.OrderedDict()
        for pair, where in parts:
            self.story.shift(where, "cr", way * pair.amount)
            old = sums.get(where.key, (where, 0))
            sums[where.key] = (where, old[1] + pair.amount)
        return [self.purse(where, amount) for where, amount in sums.values()]

    def cash(self, parts):
        return [{key: one[key] for key in ("place", "amount")} for one in self.money(parts, -1)]

    def purse(self, where, amount):
        if where.role == "cash":
            return {"as": "cash", "place": where.place, "amount": str(amount)}
        if where.role == "escrow":
            return {"as": "escrow", "lot": where.lot, "amount": str(amount)}
        if where.role == "claim":
            return {"as": where.row["as"], "lot": where.lot, "party": where.row["party"], "amount": str(amount)}
        need(where.role == "gap" and where.root in self.story.gaps, f"{self.fact.id}: nobody left the gap {where.root}")
        gap = self.story.gaps[where.root]
        need(gap.left >= amount, f"{self.fact.id}: {gap.id} leaves only {gap.left} unexplained")
        gap.left -= amount
        return {"as": "gap", "of": gap.id, **gap.where.hold, "amount": str(amount)}

    def first(self):
        parts, late = [], []
        for pair, where in self.words.pop("open", []):
            (parts if pair.sink is where else late).append((pair, where))
        self.words["missing"] += late
        if not parts:
            return
        pilot = self.pilot or self.fact.pilot
        own = [(where, pair.unit, pair.amount) for pair, where in parts]
        personal = pilot is not None and all(pilot in (where.place or where.lot) for where, _, _ in own)
        if personal and self.fact.at > self.story.begin:
            self.story.joined.setdefault(pilot, self.fact.at)
        joined = self.story.joined.get(pilot) if personal else None
        self.story.stand(self.fact, own, pilot if joined else None, joined)

    def orders(self):
        story, fact = self.story, self.fact
        seen = {pair.unit for pair in self.passes if pair.sink.lot}
        for pair, where in self.words.pop("set", []):
            left = pair.amount
            if pair.unit == "cr":
                fee = min(left, fact.total("listing_fee"))
                if fee:
                    self.words["spend:fee"].append((pair._replace(amount=fee), where))
                left -= fee
                units, price = fact.named("quantity_listed"), fact.named("price_each")
                bought = any(one.unit != "cr" for one, _ in self.words["buy"])
                listed = 0 if "cr" in seen else min(left, int(units) * centi(price)) if units and price else 0 if bought else left
                word, account = "buy", f"asset:escrow:pilot:{pair.pilot}"
            else:
                sold = any(one.unit == "cr" for one, _ in self.words["sell"])
                filled = fact.named("quantity_filled")
                listed = 0 if pair.unit in seen else left - min(left, int(filled if filled is not None else left)) if sold else left
                word, account = "sell", f"stock:market_escrow:{pair.pilot}:{self.base}:{pair.unit[5:]}"
            if listed:
                lot = story.at(account, pair.unit, fact, pair.pilot)
                self.passes.append(pair._replace(amount=listed, sink=lot))
                story.early(lot, pair.unit, listed)
            if left > listed:
                self.words[word].append((pair._replace(amount=left - listed), where))
        for pair, where in self.words.pop("unset", []):
            account = f"asset:escrow:pilot:{pair.pilot}" if pair.unit == "cr" else f"stock:market_escrow:{pair.pilot}:{self.base}:{pair.unit[5:]}"
            lot = story.at(account, pair.unit, fact, pair.pilot)
            part = min(pair.amount, story.lots[lot.lot].holds[pair.unit]) if lot.lot in story.lots else 0
            if part:
                self.passes.append(pair._replace(amount=part, source=lot))
                story.early(lot, pair.unit, -part)
            if pair.amount > part:
                self.words["found"].append((pair._replace(amount=pair.amount - part), where))

    def custody(self):
        story, fact = self.story, self.fact
        taken = self.words.pop("accept", [])
        if taken:
            lot, where = taken[0][0].source.lot, taken[0][1]
            goods = [(pair.unit, pair.amount) for pair, _ in taken]
            story.entrust(fact, lot, where.place, story.party(fact, None), goods, story.promised(fact), self.dims())
        for pair, where in self.words.pop("guest", []):
            left = pair.amount
            named = f"shipment:{fact.named('shipment_id')}"
            for id, lot in sorted(story.lots.items(), key=lambda one: one[0] != named):
                part = min(left, lot.holds[pair.unit]) if lot.begins == "custody" else 0
                if part:
                    lot.holds[pair.unit] -= part
                    left -= part
                    if any(lot.holds.values()):
                        self.put(f"hand/{id}", "move", {"goods": [{"item": pair.unit[5:], "units": str(part), "lot": id}]})
                    else:
                        self.put(f"close/{id}", "close", {}, lot=id)
            if left:
                self.words["missing"].append((pair._replace(amount=left), where))

    def work(self):
        used, labor, made, back = [], [], [], []
        for pair, where in self.words.pop("job", []):
            if pair.sink is where:
                (back if pair.source.account.startswith("expense:") else made).append((pair, where))
            else:
                (labor if pair.unit == "cr" else used).append((pair, where))
        if "spacemolt/refuel" in self.fact.causes and not any(pair.unit == "cr" for pair, _ in self.words["buy"]):
            cells = [part for part in self.words["use:fuel"] if part[0].unit != "item:fuel"]
            if cells and self.words["buy"]:
                used, made = used + cells, made + self.words.pop("buy")
                self.words["use:fuel"] = [part for part in self.words["use:fuel"] if part not in cells]
        if made and "spacemolt/use_item" in self.fact.causes:
            used += self.words.pop("use:supplies", [])
        if back:
            self.refund(back)
        if made and (used or labor):
            self.instant(used, labor, made)
        elif made:
            self.deliver(made)
        elif used or labor:
            self.start(used, labor)

    def expected(self):
        found = collections.Counter()
        for one in self.fact.results():
            for key, runs in (("produces", int(one.get("runs") or 1)), ("outputs", 1), ("produced", 1)):
                for part in one.get(key) or []:
                    found["item:" + part["item_id"]] += int(part["quantity"]) * runs
        return found

    def start(self, used, labor):
        id = f"job:{self.fact.named('job_id') or self.fact.id}"
        data = {"as": "job"}
        if used:
            data["goods"] = self.goods(used, -1)
        cash = sum(pair.amount for pair, _ in labor)
        if labor:
            data["cash"] = self.cash(labor)
        inputs = collections.Counter()
        for pair, _ in used:
            inputs[pair.unit] += pair.amount
        self.story.jobs[id] = Job(self.order, self.base, self.expected(), inputs, cash, used[0][1] if used else None, labor[0][1] if labor else None)
        self.put("begin", "begin", data, lot=id)

    def instant(self, used, labor, made):
        lot = f"job:{self.fact.id}"
        self.put("begin", "begin", {"as": "job"}, lot=lot)
        if labor:
            self.put("spend", "spend", {"by": self.money(labor, -1)}, lot=lot)
        data = {"used": self.goods(used, -1)} if used else {}
        self.put("yield", "yield", {**data, "goods": self.weighed(self.goods(made, 1)), "final": True}, lot=lot)

    def deliver(self, made):
        left = [[pair.amount, pair, where] for pair, where in made]
        for id, job in list(self.story.jobs.items()):
            goods = []
            for one in left:
                part = min(one[0], job.expected[one[1].unit]) if job.base == self.base else 0
                if part:
                    one[0] -= part
                    job.expected[one[1].unit] -= part
                    goods.append((one[1]._replace(amount=part), one[2]))
            if goods:
                self.finish(id, job, goods)
        rest = [(pair._replace(amount=amount), where) for amount, pair, where in left if amount]
        if rest:
            self.instant([], [], rest)

    def finish(self, id, job, goods):
        done, rest = sum(pair.amount for pair, _ in goods), sum(job.expected.values())
        cash = job.cash * done // (done + rest)
        used = {unit: amount * done // (done + rest) for unit, amount in sorted(job.inputs.items())}
        job.cash -= cash
        job.inputs.subtract(used)
        if cash:
            self.put(f"spend/{id}", "spend", {"by": [{"as": "escrow", "amount": str(cash)}]}, lot=id, purpose=job.order)
        lines = [{"item": unit[5:], "units": str(amount)} for unit, amount in used.items() if amount]
        end = {"left": str(rest)} if rest else {"final": True}
        data = {"used": lines} if lines else {}
        weighed = self.weighed(self.goods(goods, 1)) if len(goods) > 1 or not rest else self.goods(goods, 1, weight=str(done))
        self.put(f"yield/{id}", "yield", {**data, "goods": weighed, **end}, lot=id, purpose=job.order)
        if not rest:
            del self.story.jobs[id]

    def refund(self, back):
        want = collections.Counter()
        for pair, _ in back:
            want[pair.unit] += pair.amount
        named = f"job:{self.fact.named('job_id')}"
        for id, job in sorted(self.story.jobs.items(), key=lambda one: one[0] != named):
            holds = +job.inputs + collections.Counter({"cr": job.cash} if job.cash else {})
            if holds == want:
                goods = next((where for pair, where in back if pair.unit != "cr"), None)
                return self.call_off(job, goods, next((where for pair, where in back if pair.unit == "cr"), None))
        self.words["found"] += back

    def call_off(self, job, source, purse, early=False):
        id = next(id for id, one in self.story.jobs.items() if one is job)
        data = {}
        if job.inputs:
            data["to"] = source.hold
        if job.cash:
            data["cash"] = [{"place": purse.place}]
        for where, held in ((source, +job.inputs), (purse, {"cr": job.cash} if job.cash else {})):
            for unit, amount in held.items():
                self.story.shift(where, unit, amount)
                if early:
                    self.story.early(where, unit, amount)
        del self.story.jobs[id]
        self.put(f"close/{id}", "close", data, lot=id, purpose=job.order)

    def trades(self):
        party = self.story.party(self.fact, self.base)
        _, ships = self.split("ship")
        for pair, where in ships:
            id = f"ship:{self.fact.named('ship_id') or self.fact.id}"
            self.put("ship", "buy", {"plant": [{"lot": id, "item": "ship"}], "by": self.money([(pair, where)], -1)}, party=party)
            self.story.lots[id] = Lot("plant")
        goods, paid = self.split("buy")
        if goods and paid:
            self.put("buy", "buy", {"goods": self.weighed(self.goods(goods, 1)), "by": self.money(paid, -1)}, party=party)
        elif goods and self.fact.proven("cost") == 0:
            self.put("gain", "gain", {"how": "given", "goods": self.goods(goods, 1, amount=None)})
        elif goods:
            self.put("buy", "buy", {"goods": self.goods(goods, 1, amount=None)}, party=party)
        elif paid:
            self.unseen(paid, party)
        charge = sum(pair.amount for pair, _ in self.words.pop("charge", []))
        _, ships = self.split("sell:ship")
        if ships:
            self.ship_sold(ships, charge, party)
            charge = 0
        goods, got = self.split("sell")
        self.sold(goods, got, charge, party)
        self.handed(self.words.pop("handed", []), party)

    def ship_sold(self, got, charge, party):
        lot = f"ship:{self.fact.named('ship_id')}"
        by = self.money(got, 1)
        by[0]["amount"] = total = str(int(by[0]["amount"]) + charge)
        if lot in self.story.lots:
            charges = {"charges": [{"as": "fee", "amount": str(charge)}]} if charge else {}
            self.put("sell/ship", "sell", {"plant": [{"lot": lot, "amount": total}], "by": by, **charges}, party=party)
            del self.story.lots[lot]
        else:
            self.put("collect/ship", "collect", {"from": [{"as": "gain:ship"}], "to": by}, party=party)
            if charge:
                self.put("spend/fee", "spend", {"by": [{**by[0], "amount": str(charge)}], "into": [{"as": "fee"}]}, party=party)

    def unseen(self, paid, party):
        story, fact = self.story, self.fact
        fuel, item = fact.proven("fuel"), fact.proven("item_id", "itemId")
        units = fuel if fuel else fact.proven("quantity_filled", "quantity") if item else None
        if units and int(units) > 0:
            pilot = self.pilot or fact.pilot
            account = f"stock:ship_tank:{pilot}:fuel" if fuel else f"stock:pilot_storage:{pilot}:{self.base}:{item}"
            unit = "item:fuel" if fuel else f"item:{item}"
            where = story.at(account, unit, fact, pilot)
            story.early(where, unit, int(units))
            goods = self.goods([(Pair(unit, int(units), None, where, None, None, None), where)], 1)
            self.put("buy", "buy", {"goods": goods, "by": self.money(paid, -1)}, party=party)
        else:
            to = {"as": "advance", "lot": f"purchase:{fact.id}", "party": party}
            self.put("advance", "pay", {"from": self.money(paid, -1), "to": [{key: value for key, value in to.items() if value}]})

    def sold(self, goods, got, charge, party):
        story, fact = self.story, self.fact
        need(got or not charge, f"{fact.id}: a fee on a sale that brought nothing")
        lines = []
        if got and not goods:
            item, units = fact.proven("item_id", "itemId"), int(fact.proven("quantity_sold", "quantity_filled", "quantity") or 0)
            goods, lines = self.unshown(f"item:{item}", units, got[0][0]) if item and units > 0 else ([], [])
        lines = lines or self.goods(goods, -1) if got else []
        if lines:
            by = self.money(got, 1)
            by[0]["amount"] = str(int(by[0]["amount"]) + charge)
            charges = {"charges": [{"as": "fee", "amount": str(charge)}]} if charge else {}
            self.put("sell", "sell", {"goods": self.weighed(lines), "by": by, **charges}, party=party)
        elif got:
            by = self.money(got, 1)
            need(all(one["as"] == "cash" for one in by), f"{fact.id}: a sale of unknown goods clears a gap")
            moves = [self.raw(one["amount"], "revenue:goods", None, "asset:cash", one["place"]) for one in by]
            if charge:
                moves.append(self.raw(str(charge), "revenue:goods", None, "expense:fee", None))
            self.put("sale", "post", {"moves": moves, "note": "The export does not say which goods left"}, party=party)
        elif goods:
            self.words["missing"] += goods

    def unshown(self, unit, units, sale):
        story, item = self.story, unit[5:]
        for gap in reversed(list(story.gaps.values())):
            if (gap.how, gap.unit) == ("missing", unit) and gap.left >= units and gap.where.place == f"hold:{sale.pilot}":
                gap.left -= units
                return [], [{"item": item, "units": str(units), **gap.where.hold, "of": gap.id}]
        for account in (f"stock:pilot_cargo:{sale.pilot}:{item}", f"stock:market_escrow:{sale.pilot}:{self.base}:{item}"):
            where = story.at(account, unit, self.fact, sale.pilot)
            has = story.lots[where.lot].holds[unit] if where.lot in story.lots else 0 if where.lot else story.free[where.place, unit]
            if has >= units:
                story.early(where, unit, -units)
                return [(sale._replace(unit=unit, amount=units), where)], []
        return [], []

    @staticmethod
    def raw(amount, source, place, sink, target):
        ends = [{"account": account, "place": where} if where else {"account": account} for account, where in ((source, place), (sink, target))]
        return {"unit": "cr", "amount": amount, "from": ends[0], "to": ends[1]}

    def handed(self, goods, party):
        if not goods:
            return
        rewards = self.words.pop("earn:mission", [])
        if rewards:
            services = [{"as": "mission", "amount": str(sum(pair.amount for pair, _ in rewards))}]
            self.put("sell", "sell", {"goods": self.goods(goods, -1, amount="0"), "services": services, "by": self.money(rewards, 1)}, party=party)
        else:
            self.put("use/goods", "use", {"goods": self.goods(goods, -1), "into": [{"as": "goods"}]}, party=party)

    def gifts(self):
        story, fact = self.story, self.fact
        goods, cash = self.split("given")
        to = fact.other("target")
        if (goods or cash) and to is not None and to not in story.export.pilots:
            if goods:
                self.put("aid", "use", {"goods": self.goods(goods, -1), "into": [{"as": "aid"}]}, party=to)
            if cash:
                self.put("aid/cash", "spend", {"by": self.money(cash, -1), "into": [{"as": "aid"}]}, party=to)
        elif goods or cash:
            data = {"as": "parcel"}
            if goods:
                data["goods"] = self.goods(goods, -1)
            if cash:
                data["cash"] = self.cash(cash)
            self.put("gift", "begin", data, lot=f"gift:{fact.id}")
        goods, cash = self.split("received")
        giver = fact.other("senderId", "sender")
        if giver is None or giver in story.export.pilots:
            self.words["found"] += goods + cash
            return
        if goods:
            self.put("gain", "gain", {"how": "contributed", "goods": self.goods(goods, 1, amount=None)}, party=giver)
        if cash:
            self.put("collect", "collect", {"from": [{"as": "contributed", "party": giver}], "to": self.money(cash, 1)}, party=giver)

    def drawn(self, pair):
        lots, unit, left = self.story.lots, pair.unit, pair.amount
        named = pair.source.lot
        same = [named] if not named.endswith("?") else [id for id in lots if id.startswith(named[:-1])]
        for id in same:
            part = min(left, lots[id].holds[unit]) if id in lots and lots[id].begins == pair.source.row["begins"] else 0
            if part:
                left -= part
                yield pair._replace(amount=part, source=pair.source.into(id))
        if left:
            self.words["found"].append((pair._replace(amount=left), pair.sink))

    def passed(self):
        into, away, moved = collections.OrderedDict(), collections.OrderedDict(), collections.OrderedDict()
        roles = [(pair, {pair.source.role, pair.sink.role}) for pair in self.passes]
        built = [pair for pair, both in roles if "plant" in both]
        settled = [pair for pair, both in roles if both & {"claim", "gap"} and "plant" not in both]
        rest = [pair for pair, both in roles if not both & {"plant", "claim", "gap"}]
        if built:
            self.build(built)
        for pair in rest:
            if pair.sink.lot and not pair.source.lot:
                into.setdefault(pair.sink.lot, []).append(pair)
            elif not pair.sink.lot and not pair.source.lot:
                moved.setdefault(pair.sink.key, []).append(pair)
        for part in into.values():
            held = [(pair.source.place, pair.unit, pair.amount) for pair in part]
            for pair in part:
                self.story.shift(pair.source, pair.unit, -pair.amount)
            sink = part[0].sink
            party = self.story.party(self.fact, self.base if sink.row["begins"] in STAYS else None)
            self.story.enter(self.fact, sink, held, self.dims(), party=party)
        for pair in rest:
            if pair.source.lot:
                need(not pair.sink.lot or pair.sink.lot in self.story.lots, f"{self.fact.id}: from one lot into another that has not begun")
                for one in self.drawn(pair):
                    away.setdefault((one.source.lot, one.sink.key), []).append(one)
        for part in [*moved.values(), *away.values()]:
            self.put("move", "move", {**self.lines(part), "to": part[0].sink.hold})
        for lot in dict.fromkeys(lot for lot, _ in away):
            if self.story.lots[lot].begins not in STAYS and not any(self.story.lots[lot].holds.values()):
                self.put(f"close/{lot}", "close", {}, lot=lot)
        for pair in settled:
            self.settle(pair)

    def lines(self, part):
        data = {}
        for pair in part:
            self.story.shift(pair.source, pair.unit, -pair.amount)
            self.story.shift(pair.sink, pair.unit, pair.amount)
            add(data, pair.unit, line(pair.unit, pair.amount, pair.source.hold))
        return data

    def settle(self, pair):
        need(pair.unit == "cr", f"{self.fact.id}: only money settles a claim or a gap")
        by, to = self.money([(pair, pair.source)], -1), self.money([(pair, pair.sink)], 1)
        cash = [pair.source.role in ("cash", "escrow"), pair.sink.role in ("cash", "escrow")]
        kind = {(True, False): "pay", (False, True): "collect", (False, False): "apply"}[tuple(cash)]
        self.put(kind, kind, {"from": by, "to": to})

    def build(self, built):
        story, fact = self.story, self.fact
        ins = [pair for pair in built if pair.sink.role == "plant"]
        outs = [pair for pair in built if pair.source.role == "plant"]
        if ins:
            lot = ins[0].sink.lot
            goods = [(pair, pair.source) for pair in ins if pair.unit != "cr"]
            cash = [(pair, pair.source) for pair in ins if pair.unit == "cr"]
            item = fact.named("facility_type") or lot.split(":")[0]
            if lot in story.lots:
                if cash:
                    self.put("spend/plant", "spend", {"by": self.money(cash, -1), "into": [{"to": lot}]})
                if goods:
                    self.put("use/plant", "use", {"goods": self.goods(goods, -1), "into": [{"to": lot}]})
            elif not goods and "spacemolt_facility/buy_listing" in fact.causes:
                self.put("buy/plant", "buy", {"plant": [{"lot": lot, "item": item}], "by": self.money(cash, -1)}, party=story.party(fact, self.base))
            else:
                work = f"build:{lot}"
                self.put("begin", "begin", {"as": "build"}, lot=work)
                if cash:
                    self.put("spend", "spend", {"by": self.money(cash, -1)}, lot=work)
                used = {"used": self.goods(goods, -1)} if goods else {}
                self.put("yield", "yield", {**used, "plant": [{"lot": lot, "item": item}], "final": True}, lot=work)
            story.lots.setdefault(lot, Lot("plant"))
        if outs:
            self.dismantle(outs)

    def dismantle(self, outs):
        story, lot = self.story, outs[0].source.lot
        goods = [(pair, pair.sink) for pair in outs if pair.unit != "cr"]
        cash = [(pair, pair.sink) for pair in outs if pair.unit == "cr"]
        if goods:
            self.put("gain", "gain", {"how": "salvaged", "goods": self.goods(goods, 1, amount=None)})
        if cash and lot in story.lots:
            self.put("sell/plant", "sell", {"plant": [{"lot": lot, "amount": str(sum(pair.amount for pair, _ in cash))}], "by": self.money(cash, 1)})
        elif cash:
            self.put("earn/salvage", "earn", {"services": [{"as": "salvage"}], "by": self.money(cash, 1)})
        elif lot in story.lots:
            self.put(f"close/{lot}", "close", {"into": [{"as": "disposal"}]}, lot=lot)
        story.lots.pop(lot, None)

    def plain(self):
        fact, story, lost = self.fact, self.story, []
        if fact.causes & SHIP_LOST:
            aboard = {f"{kind}:{fact.pilot}" for kind in ON_BOARD}
            lost = [(place, unit, amount) for (place, unit), amount in sorted(story.free.items()) if amount > 0 and place in aboard]
            story.notes["a ship was lost, and nobody says whether it is one that we bought"] += 1
        for word in sorted(word for word in self.words if ":" in word):
            goods, cash = self.split(word)
            head, _, tail = word.partition(":")
            party = story.party(fact, None)
            basis = next(({"basis": pair.sink.row["basis"]} for pair, _ in goods if pair.sink.row.get("basis")), {})
            if head == "spend" and cash:
                self.put(f"spend/{tail}", "spend", {"by": self.money(cash, -1), "into": [{"as": tail}]}, party=party)
            elif head == "use" and goods:
                self.put(f"use/{tail}", "use", {"goods": self.goods(goods, -1), "into": [{"as": tail}], **basis})
            elif head == "earn" and cash:
                self.put(f"earn/{tail}", "earn", {"services": [{"as": tail}], "by": self.money(cash, 1)}, party=party)
            elif head == "gain" and goods:
                self.put("gain", "gain", {"how": tail, "goods": self.goods(goods, 1, amount=None)})
            elif head == "lose":
                self.lose(tail, goods, cash, lost)
                lost = []
            elif head == "collect" and cash:
                self.put("collect", "collect", {"from": [{"as": tail, "party": "insurer"}], "to": self.money(cash, 1)})
            elif head == "advance" and cash:
                due = {"dueMs": str(fact.at + int(fact.named("ticks")) * TICK)} if fact.named("ticks") else {}
                self.put("advance", "pay", {"from": self.money(cash, -1), "to": [{"as": "advance", "lot": f"{tail}:{fact.id}", "party": "insurer", **due}]})
            elif head == "hold":
                self.reserve(tail, cash)
        if lost:
            self.lose("casualty", [], [], lost)

    def lose(self, cause, goods, cash, lost):
        story, lines = self.story, []
        for pair, where in goods:
            own = min(pair.amount, max(story.free[where.place, pair.unit], 0)) if where.role == "goods" and not where.lot else pair.amount
            left = pair.amount - own
            for id, lot in story.lots.items():
                part = min(left, lot.holds[pair.unit]) if lot.begins == "custody" and lot.place == where.place else 0
                if part:
                    lot.holds[pair.unit] -= part
                    left -= part
                    story.notes["goods of others were lost, and nobody says what we owe for them"] += 1
                    lines.append({"item": pair.unit[5:], "units": str(part), "lot": id})
            if own + left:
                lines += self.goods([(pair._replace(amount=own + left), where)], -1)
        for place, unit, amount in lost:
            story.free[place, unit] -= amount
            lines.append({"item": unit[5:], "units": str(amount), "place": place})
        data = {"goods": lines} if lines else {}
        if cash:
            data["cash"] = self.cash(cash)
        self.put(f"lose/{cause}", "lose", {"cause": cause, **data})

    def reserve(self, name, cash):
        lot = f"{name}:{self.pilot or self.fact.pilot}"
        for pair, where in cash:
            held = self.story.lots.get(lot)
            if pair.source is where:
                if held is None:
                    self.story.lots[lot] = held = Lot("reserve")
                    self.put(f"begin/{lot}", "begin", {"as": "contract", "cash": [{"place": where.place, "amount": str(pair.amount)}]}, lot=lot, party="empire")
                else:
                    self.put(f"into/{lot}", "move", {"cash": [{"place": where.place, "amount": str(pair.amount)}], "to": {"lot": lot}})
                held.holds["cr"] += pair.amount
                self.story.shift(where, "cr", -pair.amount)
            elif held and held.holds["cr"] >= pair.amount:
                self.put("move", "move", {"cash": [{"lot": lot, "amount": str(pair.amount)}], "to": {"place": where.place}})
                held.holds["cr"] -= pair.amount
                self.story.shift(where, "cr", pair.amount)
            else:
                self.words["found"].append((pair, where))
