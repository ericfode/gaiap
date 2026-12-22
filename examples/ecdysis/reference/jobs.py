"""Tells what went into a job, what it made and what came back. Where ecdysis posts nothing, the answers and messages say it."""
import collections

from export import LISTED, TREASURY
from pairs import Pair, Plant, line, nearest
from said import CALLED_OFF, units


class Job:
    def __init__(self, pilot, order, base, facility, expected):
        self.pilot, self.order, self.base, self.facility, self.expected = pilot, order, base, facility, expected
        self.whole, self.holds, self.made, self.homes, self.parts = collections.Counter(), collections.Counter(), 0, {}, 0

    @property
    def makes(self):
        rest = [{"item": unit[5:], "units": str(units)} for unit, units in sorted(self.expected.items()) if units]
        return {"makes": rest} if rest else {}

    def gives(self, made):
        self.made += made
        whole, before = self.made + sum(self.expected.values()), self.holds
        self.holds = collections.Counter({unit: amount - nearest(amount, self.made, whole) for unit, amount in self.whole.items()})
        return before - self.holds


class Jobs:
    def work(self):
        used, labor, made, back = [], [], [], []
        for pair, where in filter(None, map(self.fresh, self.words.pop("job", []))):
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
        if back or self.fact.cancelled():
            self.cancel(back)
        bills = self.fact.queued() if self.lead else []
        parts = [*used, *labor, *self.unbooked(bills, [*used, *labor])]
        if made and parts and not bills:
            self.instant(used, labor, made)
            return
        if parts:
            self.start(bills, parts)
        if made or self.fact.landed:
            self.deliver(made)

    def fresh(self, part):
        pair, where = part
        if not (where.place or "").startswith("locker:"):
            return part
        amount = abs(self.story.explained(where, pair.unit, pair.amount if pair.sink is where else -pair.amount))
        return (pair._replace(amount=amount), where) if amount else None

    def unbooked(self, bills, parts):
        want = sum((bill for _, bill in bills), collections.Counter()) - self.sums(parts)
        for unit, amount in sorted(want.items()):
            seen = next((where for pair, where in parts if pair.unit == "cr" == unit), None)
            where = self.lender(unit, amount, seen)
            if where:
                self.story.early(where, unit, -amount)
                yield self.pair(unit, amount), where
            elif seen:
                purse = seen.gap.where if seen.gap else seen
                self.words["found"].append((self.pair(unit, amount), purse))
                yield self.pair(unit, amount), purse
            else:
                self.story.notes["more went into a job than the books held, so its products cost too little"] += 1

    def lender(self, unit, amount, seen):
        story, fact = self.story, self.fact
        named = str(fact.named("source", "deliver_to") or "").split(":")[0]
        if unit == "cr":
            paid = named == "faction" or not named and not seen and fact.event.get("kind") == "command"
            return story.at(TREASURY, "cr", fact, None) if paid else None
        for venue in {"faction": ["faction"], "storage": ["station"], "cargo": []}.get(named, ["station", "faction"]):
            where = story.at(self.shelf(venue, unit[5:], self.base), unit, fact, fact.pilot)
            if story.free[where.place, unit] >= amount:
                return where
        return None

    def shelf(self, venue, item, base):
        return {"faction": f"stock:lockbox:{base}:{item}", "cargo": f"stock:pilot_cargo:{self.pilot}:{item}"}.get(venue, f"stock:pilot_storage:{self.pilot}:{base}:{item}")

    def pair(self, unit, amount):
        return Pair(unit, amount, None, None, self.order, self.base, self.pilot)

    @staticmethod
    def sums(parts):
        sums = collections.Counter()
        for pair, _ in parts:
            sums[pair.unit] += pair.amount
        return sums

    @staticmethod
    def expected(results):
        found = collections.Counter()
        for one in results:
            for key, runs in (("produces", int(one.get("runs") or 1)), ("outputs", 1), ("produced", 1)):
                for part in one.get(key) or []:
                    found[f"item:{part['item_id']}"] += int(part["quantity"]) * runs
        return found

    def start(self, bills, parts):
        left = [[pair.amount, pair, where] for pair, where in parts]
        for one, bill in bills[:-1]:
            self.queue(one["job_id"], [one], self.billed(left, bill))
        if bills:
            self.queue(bills[-1][0]["job_id"], [bills[-1][0]], self.billed(left))
        else:
            self.queue(self.fact.named("job_id") or self.fact.id, self.fact.results(), self.billed(left))

    @staticmethod
    def billed(left, most=None):
        parts = []
        for row in left:
            part = row[0] if most is None else min(row[0], most[row[1].unit])
            if part:
                row[0] -= part
                parts.append((row[1]._replace(amount=part), row[2]))
                if most:
                    most[row[1].unit] -= part
        return parts

    def queue(self, name, results, parts):
        id, job = f"job:{name}", Job(self.pilot, self.order, self.base, self.fact.named("facility_id"), self.expected(results))
        used, labor = ([part for part in parts if (part[0].unit == "cr") == money] for money in (False, True))
        for pair, where in parts:
            job.holds[pair.unit] += pair.amount
            job.homes.setdefault(pair.unit, where.gap.where if where.gap else where)
        job.whole = job.holds
        self.story.jobs[id] = job
        goods = {"goods": self.goods(used, -1)} if used else {}
        self.begun("begin", {"as": "job", **goods, **job.makes}, labor, {"as": "escrow", "lot": id}, lot=id)

    def instant(self, used, labor, made):
        lot = f"job:{self.fact.id}"
        self.put("begin", "begin", {"as": "job"}, lot=lot)
        if labor:
            self.put("spend", "spend", {"by": self.money(labor, -1)}, lot=lot)
        data = {"used": self.goods(used, -1)} if used else {}
        self.put("yield", "yield", {**data, "goods": self.goods(made, 1), "final": True}, lot=lot)

    def deliver(self, made):
        story, pilot = self.story, self.pilot
        told = collections.Counter(self.fact.landed) if self.lead else collections.Counter()
        for (venue, unit), amount in told.items():
            story.delivered[pilot, unit] += amount if venue == "faction" else 0
        rows = [[pair.amount, pair.unit, where] for pair, where in made]
        for amount, unit, where in rows:
            for key in sorted((key for key in told if key[1] == unit), key=lambda key: key[0] != self.venue(where)):
                part = min(amount, told[key])
                told[key] -= part
                amount -= part
        rows += [[amount, unit, venue] for (venue, unit), amount in sorted((+told).items())]
        for id, job in self.sources():
            goods = []
            for row in rows:
                part = min(row[0], job.expected[row[1]])
                if part:
                    row[0] -= part
                    job.expected[row[1]] -= part
                    goods.append((self.pair(row[1], part), self.landing(job, row[2], row[1], part)))
            if goods:
                self.finish(id, job, goods)
        self.left_over([row for row in rows if row[0]])

    @staticmethod
    def venue(where):
        return {"locker": "station", "hold": "cargo"}.get(where.place.split(":")[0], "faction")

    def sources(self):
        still, shop = set(), None
        if self.fact.did(LISTED):
            still, shop = {f"job:{one.get('job_id')}" for one in self.fact.details.get("jobs") or []}, self.fact.named("facility_id")
        jobs = [(id, job) for id, job in self.story.jobs.items()
                if id not in still and (shop is None or job.facility in (None, shop)) and (job.pilot == self.pilot or job.base == self.base)]
        return sorted(jobs, key=lambda one: (one[1].pilot != self.pilot, one[1].base != self.base))

    def landing(self, job, where, unit, amount):
        story, account = self.story, self.shelf(where, unit[5:], job.base) if isinstance(where, str) else where.account.replace(f":{self.base}:", f":{job.base}:")
        if not isinstance(where, str):
            story.early(where, unit, -amount)
        there = story.at(account, unit, self.fact, self.pilot)
        story.early(there, unit, amount)
        return there

    def left_over(self, rows):
        story, rest = self.story, []
        for amount, unit, where in rows:
            if isinstance(where, str):
                story.notes["a message names goods that no open job expects, so they wait until somebody sees them"] += 1
                continue
            twice = min(amount, story.delivered[self.pilot, unit]) if self.fact.did(LISTED) else 0
            if twice:
                story.delivered[self.pilot, unit] -= twice
                story.early(where, unit, -twice)
                story.notes["ecdysis booked the goods of a job twice, at the message and when it read the queue"] += 1
            if amount > twice:
                rest.append((self.pair(unit, amount - twice), where))
        if rest:
            self.instant([], [], rest)

    def finish(self, id, job, goods):
        used, rest = job.gives(sum(pair.amount for pair, _ in goods)), sum(job.expected.values())
        cash = used.pop("cr", 0)
        lot, here = id, {}
        kinds = {pair.unit for pair, _ in goods} | {unit for unit, amount in job.expected.items() if amount}
        if (job.parts or rest) and len(kinds) > 1:
            self.story.notes["a job brought several goods in parts, and each part took its share of the cost by units"] += 1
        if rest:
            job.parts += 1
            lot, here = f"{id}/{job.parts}", {"lot": id}
            self.put(f"begin/{lot}", "begin", {"as": "job"}, lot=lot, purpose=job.order)
        if cash:
            self.put(f"spend/{lot}", "spend", {"by": [{"as": "escrow", **here, "amount": str(cash)}]}, lot=lot, purpose=job.order)
        lines = [{"item": unit[5:], "units": str(amount), **here} for unit, amount in sorted(used.items())]
        data = {"used": lines} if lines else {}
        self.put(f"yield/{lot}", "yield", {**data, "goods": self.goods(goods, 1), "final": True}, lot=lot, purpose=job.order)
        if rest:
            self.put(f"amend/{lot}", "amend", job.makes, lot=id, purpose=job.order)
        else:
            del self.story.jobs[id]

    def cancel(self, back):
        jobs, named = self.story.jobs, self.fact.cancelled() if self.lead else []
        for id, bill in named or [(id, None) for id, job in jobs.items() if job.holds == self.sums(back)][:1]:
            if id in jobs:
                back = self.undo(id, bill, back)
        self.words["found"] += back

    def undo(self, id, bill, back):
        story, job = self.story, self.story.jobs.pop(id)
        want, homes, rest = job.holds & (job.holds if bill is None else bill), collections.OrderedDict(), []
        self.waste(id, job, job.holds - want)
        for pair, where in back:
            part = min(pair.amount, want[pair.unit])
            want[pair.unit] -= part
            if part:
                homes.setdefault((pair.unit == "cr", where.key), []).append((pair._replace(amount=part), where))
            if pair.amount > part:
                rest.append((pair._replace(amount=pair.amount - part), where))
        for unit, amount in sorted((+want).items()):
            where = job.homes[unit]
            story.early(where, unit, amount)
            homes.setdefault((unit == "cr", where.key), []).append((self.pair(unit, amount), where))
        self.closed(id, job, homes)
        return rest

    def launched(self):
        story = self.story
        for one in self.fact.told.get("ship_commission_complete", ()) if self.lead else ():
            lot, ship, place = f"commission:{one['commissionId']}", one.get("shipId") or one["commissionId"], one.get("baseId") or self.base
            held, item = story.lots.pop(lot, None), story.fleet.item(one.get("shipClass"))
            story.fleet.parked[ship] = place
            if held is None:
                if f"ship:{ship}" not in story.ended:
                    story.there(self.fact, f"ship:{ship}", item, None, self.fact.pilot)
                continue
            cash, used = held.holds.pop("cr", 0), [line(unit, units, {}) for unit, units in sorted((+held.holds).items())]
            if cash:
                self.put(f"spend/{lot}", "spend", {"by": [{"as": "escrow", "amount": str(cash)}]}, lot=lot, place=place)
            self.put(f"yield/{lot}", "yield", {**({"used": used} if used else {}), "plant": [{"lot": f"ship:{ship}", "item": item}], "final": True}, lot=lot, place=place)
            story.lots[f"ship:{ship}"] = Plant(item)

    def called_off(self):
        story, fact, lot = self.story, self.fact, f"commission:{self.fact.commission}"
        if not fact.did(CALLED_OFF) or lot not in story.lots or fact.proven("refund") is None:
            return
        back = collections.Counter(cr=fact.total("refund")) + units(fact.details.get("materials_returned"))
        for pair in self.passes:
            back[pair.unit] -= pair.amount if pair.source.lot == lot else 0
        for unit, amount in sorted((+back).items()):
            accounts = ("asset:ship_commission", TREASURY) if unit == "cr" else (f"stock:commission_materials:{unit[5:]}", self.shelf("station", unit[5:], self.base))
            source, sink = (story.at(account, unit, fact, self.pilot) for account in accounts)
            story.early(sink, unit, amount)
            self.passes.append(self.pair(unit, amount)._replace(source=source, sink=sink))
        self.passed()
        lost = +story.lots[lot].holds
        if lost:
            self.waste(lot, self, lost)
            self.put(f"close/{lot}", "close", {}, lot=lot)
        del story.lots[lot]

    def waste(self, id, job, lost):
        goods = [{"item": unit[5:], "units": str(units), "lot": id} for unit, units in sorted(lost.items()) if unit != "cr"]
        if goods:
            self.put(f"use/{id}", "use", {"goods": goods, "into": [{"as": "waste"}]}, purpose=job.order)
        if lost["cr"]:
            self.put(f"spend/{id}", "spend", {"by": [{"as": "escrow", "lot": id, "amount": str(lost["cr"])}], "into": [{"as": "waste"}]}, purpose=job.order)

    def closed(self, id, job, homes):
        data = {}
        for (money, _), parts in homes.items():
            where, total = parts[0][1], sum(pair.amount for pair, _ in parts)
            if where.gap:
                self.put("pay", "pay", {"from": [{"as": "escrow", "lot": id, "amount": str(total)}], "to": self.money(parts, 1)}, purpose=job.order)
                continue
            for pair, _ in parts:
                self.story.shift(where, pair.unit, pair.amount)
            if money and "cash" not in data:
                data["cash"] = [{"place": where.place}]
            elif not money and "to" not in data:
                data["to"] = where.hold
            else:
                lines = {"cash": [{"lot": id, "amount": str(total)}]} if money else {"goods": [{"item": pair.unit[5:], "units": str(pair.amount), "lot": id} for pair, _ in parts]}
                self.put(f"move/{id}", "move", {**lines, "to": where.hold}, purpose=job.order)
        self.put(f"close/{id}", "close", data, lot=id, purpose=job.order)
