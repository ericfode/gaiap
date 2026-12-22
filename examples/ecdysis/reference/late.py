"""Books an answer that came too late for ecdysis as if it had come in time, if the readings around it show what it says."""
import collections

from export import BID, CANCEL, GIVES, RECEIPTS, WALLET, Fact
from pairs import GUESSED, NOBODY, pairs
from rows import about, centi


class Recall:
    def recall(self):
        asked = set()
        for late in [fact for fact in self.facts if fact.unread]:
            rows = self.pairs[late.id]
            request = late.request or late.id
            with about(late.id):
                if request in asked or not self.recalled(late):
                    self.pairs[late.id] = self.dealt(late, rows) if rows else rows
            asked.add(request)
        self.facts.sort(key=Fact.order)

    def recalled(self, late):
        made, near = pairs(self.export.register, late, list(self.legs(late)), collections.Counter()), self.around(late)
        if late.handed and self.booked(made, [fact for fact in near if fact.order() <= late.order()]):
            return False
        older = self.export.since(late) <= self.export.start
        moved, cells, spots = collections.Counter(), collections.defaultdict(list), {}
        for pair in made:
            for where, way in (pair.sink, 1), (pair.source, -1):
                if where.place:
                    moved[where.key, pair.unit] += way * pair.amount
                    cells[where.key, pair.unit].append(where)
        moved = {spot: amount for spot, amount in moved.items() if amount}
        for spot, amount in moved.items():
            shown = [(sum(pair.amount for pair in self.pairs[fact.id] if self.shows(late, fact, pair, spot, amount > 0)), fact) for fact in near]
            fits = [(fact is not late, total != abs(amount), fact.order(), fact) for total, fact in shown if total == abs(amount) or total > abs(amount) and not older]
            if fits:
                spots[spot] = min(fits)[-1]
            elif cells[spot][0].place.startswith(("wallet:", "hold:")):
                if not late.handed:
                    self.notes["an answer that came late states a trade that the readings around it do not show"] += 1
                return False
        first = min([late, *spots.values()], key=Fact.order)
        new = late if first is late else self.again(late, first)
        for spot, amount in moved.items():
            if spot in spots:
                self.take(late, spots[spot], spot, amount)
                self.travels.append((cells[spot][0].place, spot[1], new.at, spots[spot].at))
            for where in cells[spot]:
                where.early = spot not in spots
        for pair in made if late.handed and self.export.member(late.args["target"], late.at) else ():
            self.ahead[("between", None, "gift"), pair.unit] += pair.amount
        self.rests[new.id] += spots.values()
        if new is not late:
            self.facts.append(new)
        self.pairs[new.id] = self.dealt(new, made) + self.pairs.get(new.id, [])
        return True

    def booked(self, made, near):
        def way(pair):
            return pair.unit, pair.amount, pair.source.key, pair.sink.key
        done = {way(pair) for fact in near for pair in self.pairs[fact.id]}
        return any(way(pair) in done for pair in made)

    @staticmethod
    def again(late, first):
        payload = {key: value for key, value in late.event["payload_json"].items() if key != "events"}
        new = Fact(f"{first.id}/{late.id}", first.at, late.received, late.evidence, {**late.event, "payload_json": payload})
        new.seen_at = late.at
        return new

    def around(self, late):
        def order(row):
            return int(row["at_ms"]), int(row["event_id"].split(":")[1])
        told = late.order()[:2]
        later = [order(row) for row in self.export.events.values() if row["pilot_id"] == late.pilot and row["payload_json"].get("signal") not in RECEIPTS]
        since, until = self.export.since(late), min((at for at in later if at > told), default=told)
        return [fact for fact in self.facts if since <= fact.at and fact.order()[:2] <= until]

    def shows(self, late, fact, pair, spot, up):
        mine, far = (pair.sink, pair.source) if up else (pair.source, pair.sink)
        said = pair.word == GUESSED if far.held else self.market(fact, pair)[1] == ("found" if up else "missing")
        return (mine.key, pair.unit) == spot and (said or fact is late)

    def take(self, late, fact, spot, amount):
        rows, left, up = [], abs(amount), amount > 0
        for pair in sorted(self.pairs[fact.id], key=lambda pair: pair.word == GUESSED):
            part = min(left, pair.amount) if self.shows(late, fact, pair, spot, up) else 0
            left -= part
            if (pair.source if up else pair.sink).held:
                nobody = self.at(NOBODY if pair.unit == "cr" else f"{NOBODY}:{pair.unit[5:]}", pair.unit, fact, fact.pilot)
                rows.append(pair._replace(amount=part, word=None, **{"sink" if up else "source": nobody}))
            rows.append(pair._replace(amount=pair.amount - part))
        self.pairs[fact.id] = [pair for pair in rows if pair.amount]

    def legs(self, late):
        for number, (unit, source, sink, amount) in enumerate(self.moves(late) if late.handed else self.due(late)):
            for account, change in (source, -amount), (sink, amount):
                yield {"group_id": f"{late.id}/{number}", "unit": unit, "account_id": account, "amount": change,
                       "order_id": late.event.get("order_id"), "base_id": late.place, "pilot_id": late.pilot}

    @staticmethod
    def moves(late):
        gives, target, source, purse = late.did(GIVES), late.args["target"], late.args.get("source") or "cargo", f"{WALLET}{late.pilot}"
        if source == "cargo":
            if target == "faction":
                yield ("cr", purse, "asset:transfer_control_out:treasury", late.total("amount")) if gives else ("cr", "asset:transfer_control_in:treasury", purse, late.total("amount"))
            else:
                yield "cr", purse, "asset:transfer_control_out:fleet", late.total("credits_sent")
        for one in late.results():
            item = one.get("item_id")
            hold, locker, store = f"stock:pilot_cargo:{late.pilot}:{item}", f"stock:pilot_storage:{late.pilot}:{late.place}:{item}", f"stock:lockbox:{late.place}:{item}"
            spots = {"cargo": hold, "storage": locker, "self": locker, "faction": store}
            far = spots.get(target, f"stock:gift_transit:{late.place}:{item}")
            if item not in (None, "credits", "fuel") and source in spots:
                yield f"item:{item}", *((spots[source], far) if gives else (far if source == "cargo" else spots[source], hold)), int(one.get("quantity") or 0)

    @staticmethod
    def due(late):
        purse, fee, spent = f"{WALLET}{late.pilot}", late.total("listing_fee"), late.total("total_spent")
        came = late.total("total_earned") + sum(amount for _, amount in late.returned())
        for one in late.results():
            back = one.get("returned_items") or {}
            item = back.get("item_id") or one.get("item_id")
            unit, hold, locker = f"item:{item}", f"stock:pilot_cargo:{late.pilot}:{item}", f"stock:pilot_storage:{late.pilot}:{late.place}:{item}"
            filled = late.filled(one)
            if late.did(CANCEL):
                yield unit, f"expense:cogs_volume:{item}", hold if one.get("delivered_to") == "cargo" else locker, int(back.get("quantity") or 0)
            elif late.did(BID):
                stored = one.get("delivered_to_storage")
                stored = int(stored) if stored is not None else filled if late.args.get("deliver_to") == "storage" else 0
                yield unit, f"revenue:purchase_volume:{item}", hold, filled - stored
                yield unit, f"revenue:purchase_volume:{item}", locker, stored
            else:
                units, stored = filled + int(one.get("quantity_listed") or 0) or int(one.get("quantity") or 0), int(one.get("from_storage") or 0)
                yield unit, hold, f"expense:cogs_volume:{item}", units - stored
                yield unit, locker, f"expense:cogs_volume:{item}", stored
            came += sum(centi(fill.get("reserve_bonus") or 0) for fill in one.get("fills") or [])
        if late.did(BID):
            yield "cr", purse, "expense:market_purchase", spent + fee + sum(worth + tax for _, worth, tax in late.waiting())
        else:
            yield "cr", "revenue:market_sale", purse, came
            yield "cr", purse, "expense:exchange_or_service_fee", fee
