"""Ties every posting to the fact that caused it and the time it became known, and builds each export on the one before it."""
import collections
import json
import re

from rows import HERE, TABLES, about, centi, in_order, joined, need, some, summed, whole
from said import CALLED_OFF, HEARD, NEWS, SUPPLIED, offers

HOUR = 3_600_000
DAY = 24 * HOUR
KEPT = 6 * DAY
NAME = re.compile(r"[A-Za-z0-9:_./-]{1,192}")
ODD = re.compile(r"[^A-Za-z0-9:_/-]")
CONTROLS = {"prior_cash": "reclassify_prior_cash", "bounty": "reclassify_detention_bounties"}
SCRAPPED, REFITTED, SOLD = "spacemolt_ship/scrap_ship", "spacemolt_ship/refit_ship", "spacemolt_ship/sell_ship_to_order"
BOUGHT = "spacemolt_ship/buy_listed_ship"
BOARDED = {"spacemolt_ship/switch_ship", BOUGHT}
FLIGHTS = {*BOARDED, SCRAPPED, REFITTED, SOLD}
CANCELLED, LISTED = "spacemolt_facility/job_cancel", "spacemolt_facility/job_list"
GIVES, TAKES = "spacemolt_storage/deposit", "spacemolt_storage/withdraw"
SALE, BID, ASK, CANCEL = "spacemolt/sell", "spacemolt_market/create_buy_order", "spacemolt_market/create_sell_order", "spacemolt_market/cancel_order"
DESK = {"spacemolt_faction_commerce/create_buy_order", "spacemolt_faction_commerce/create_sell_order"}
BEFORE, OLDER, ENDED = "before", "older", 0
TURNS = {"assigned", "released", "cycle_marked"}
RECEIPTS = {"command_uncertain", "command_resolved", "cancel_reconciled"}
BLOWN, DEATHS = "spacemolt/self_destruct", {"ship_lost", "player_died", "spacemolt/self_destruct"}
WALLET, TREASURY = "asset:pilot_wallet:", "asset:faction_treasury"
STORES = {"lockbox": "{base}", "bunker": "bunker:{base}", "personal_storage": "locker:{base}:{owner}"}
Look = collections.namedtuple("Look", "at id places")
Fill = collections.namedtuple("Fill", "number own side unit units worth bonus party order", defaults=[None])
PEERS = ("seller", "partner_id", "target_id", "counterparty_id", "from_player_id", "to_player_id", "player_id", "shipper", "carrier")


class Register:
    def __init__(self):
        book = json.loads((HERE / "accounts.json").read_text())
        self.bases, self.parties, self.rows, self.known = book["bases"], book["parties"], [], {}
        for row in book["accounts"]:
            pattern = re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>[^:]+)", re.escape(row["account"]))
            fixed = sum(not part.startswith("{") for part in row["account"].split(":"))
            self.rows.append((fixed, re.compile(pattern), row))

    def find(self, account, unit):
        key = (account, unit == "cr")
        if key not in self.known:
            found = [(fixed, row, match.groupdict()) for fixed, pattern, row in self.rows
                     if (row["unit"] == "cr") == key[1] and (match := pattern.fullmatch(account))]
            need(found, f"{account} in {unit} is not in accounts.json")
            best = max(fixed for fixed, _, _ in found)
            found = [(row, names) for fixed, row, names in found if fixed == best]
            need(len(found) == 1, f"{account} fits several patterns")
            need(found[0][0]["role"] != "unused", f"{account} has no known writer, so nobody knows what it means")
            self.known[key] = found[0]
        return self.known[key]


class Fact:
    def __init__(self, id, at, received, evidence=None, event=None):
        self.id, self.at, self.seen_at, self.received, self.evidence = id, at, at, received, evidence
        self.event = event or {}
        self.legs, self.asked, self.message = [], {}, self
        payload = self.event.get("payload_json") or {}
        later = payload.get("detail") or {} if payload.get("signal") == "command_resolved" else {}
        asked = payload if payload.get("tool") else later
        self.told = collections.defaultdict(list)
        for one in payload.get("events") or []:
            self.told[one["name"]].append(one.get("detail") or {})
        self.details = asked.get("details") or {}
        arrived = self.details.get("passenger_arrivals")
        if arrived and "passenger_arrivals" not in self.told:
            self.told["passenger_arrivals"].append({"fareCollected": arrived.get("fare_collected"), "reserveBonus": arrived.get("reserve_bonus")})
        self.seen = {name: told[-1] for name, told in self.told.items()}
        self.died = self.seen.get("player_died") or {}
        self.args = asked.get("args") or {}
        self.request = asked.get("requestId")
        self.since = min(at, int(asked.get("decisionAtMs") or at) + 1)
        self.nobody, self.nowhere = (None, None) if evidence else ("before", "elsewhere")
        self.pilot = self.event.get("pilot_id")
        self.place = later.get("requestBaseId") or self.event.get("base_id") or self.event.get("poi_id") or self.event.get("system_id")
        self.causes = {self.event.get("kind"), *self.seen, f"{asked.get('tool')}/{asked.get('action')}"}
        self.done = asked.get("outcome") in (None, "ok", "acknowledged")
        self.late = bool(later)
        self.fills = [Fill(number, *fill) for number, fill in enumerate((*self.answered(asked.get("action") or ""), *self.heard(self.told["exchange_fill"])))]
        self.landed = collections.Counter()
        for one in self.told["crafting_update"]:
            for part in one.get("outputs") or []:
                self.landed[one.get("storage") or "station", f"item:{part['itemId']}"] += int(part["quantity"])

    @property
    def handed(self):
        return bool(self.causes & {GIVES, TAKES}) and self.args.get("target") is not None

    @property
    def unread(self):
        if not (self.late and self.done and (self.handed or self.causes & {SALE, BID, ASK, CANCEL})) or self.details.get("faction_order"):
            return False
        sums = [one.get("total_spent" if BID in self.causes else "total_earned") for one in self.results() if self.filled(one)]
        return None not in sums and not any(leg["suspense_root_id"] for _, leg in self.legs)

    @staticmethod
    def filled(one):
        return int(one.get("quantity_sold", one.get("quantity_filled")) or 0)

    @property
    def signs(self):
        return {name for name in self.causes & DEATHS if name != BLOWN or self.done}

    @property
    def sunk(self):
        if self.signs:
            return "casualty"
        return "capture" if self.pilot and (self.seen.get("ship_captured") or {}).get("formerOwnerId") == self.pilot else None

    def answered(self, action):
        side = next((side for side in ("buy", "sell") if side in action), None)
        rows = self.results() if side else []
        own, several = not self.causes & DESK, len({one.get("item_id") for one in rows}) > 1
        for result in rows:
            unit, worth = f"item:{result.get('item_id')}", self.found(("total_spent", "total_earned"), [result])
            for one in result.get("fills") or []:
                units, bonus = int(one["quantity"]), centi(one.get("reserve_bonus") or 0)
                yield own, side, unit, units, units * centi(one["price_each"]), bonus, one.get("counterparty")
            if (several or not own) and not result.get("fills") and self.filled(result) and worth is not None:
                yield own, side, unit, self.filled(result), centi(worth), 0, None

    @staticmethod
    def heard(told):
        for one in told:
            units, price = int(one.get("quantity") or 0), centi(one.get("priceEach") or 0)
            yield not one.get("factionOrder"), one.get("side"), f"item:{one.get('itemId')}", units, units * price, 0, one.get("counterpartyPilotId"), one.get("orderId")

    def prices(self):
        sold, contract = [fill for fill in self.fills if fill.own and fill.side == "sell"], self.details.get("contract") or {}
        if sold and all(fill.worth for fill in sold):
            yield "sell", sum(fill.worth for fill in sold), sum(fill.bonus for fill in sold)
        if self.did("spacemolt/unload_passenger") and self.proven("fare_collected") is not None:
            yield "earn:fare", self.total("fare_collected"), self.total("reserve_bonus")
        if self.did("spacemolt_shipping/deliver") and contract.get("carrier_payout") is not None:
            bonus = centi(contract.get("reserve_bonus") or 0)
            yield "earn:freight", centi(contract["carrier_payout"]) - bonus, bonus

    def did(self, name):
        return self.done and name in self.causes

    def results(self):
        return [self.listing(one) for one in self.details.get("results") or [self.details] if isinstance(one, dict) and one.get("success") is not False]

    @staticmethod
    def listing(one):
        rest = one.get("auto_listed")
        done = {"quantity_filled": one.get("quantity_sold", one.get("quantity"))}
        return {**one, **done, **rest, "quantity_listed": rest.get("quantity"), "remaining_escrowed": rest.get("escrow")} if rest else one

    @property
    def listed(self):
        return any(one.get("auto_listed") for one in self.results())

    @staticmethod
    def bill(one, name):
        if not isinstance(one.get(name), dict):
            return None
        sums = collections.Counter(cr=sum(centi(one[name].get(part) or 0) for part in ("labor", "fee")))
        for part in one[name].get("inputs") or []:
            sums[f"item:{part['item_id']}"] += int(part["quantity"])
        return +sums

    def queued(self):
        jobs = [(one, self.bill(one, "escrowed")) for one in self.results() if self.done and one.get("job_id")]
        return [(one, bill) for one, bill in jobs if bill]

    def cancelled(self):
        if not self.done or CANCELLED not in self.causes and self.details.get("action") != "job_cancel":
            return []
        jobs = [one for one in self.results() if one.get("job_id")] or [self.args]
        return [(f"job:{one['job_id']}", self.bill(one, "refunded")) for one in jobs if one.get("job_id")]

    @property
    def commission(self):
        return self.named("commission_id") or (self.args.get("id") if self.causes & {SUPPLIED, CALLED_OFF} else None)

    @property
    def works(self):
        return bool(self.queued() or self.cancelled() or self.landed or self.causes & NEWS or self.did(CALLED_OFF))

    def named(self, *keys):
        return self.found(keys, (*self.results(), self.details, *self.seen.values(), self.args))

    def proven(self, *keys):
        return self.found(keys, (*self.results(), self.details, *self.seen.values()))

    def other(self, *keys):
        return self.found((*keys, *PEERS), (*self.results(), self.details, *self.seen.values(), self.args), self.pilot)

    @property
    def partner(self):
        named = {fill.party for fill in self.fills if fill.own}
        return named.pop() if len(named) == 1 else None

    @staticmethod
    def found(keys, places, but=None):
        return next((place[key] for key in keys for place in places if place.get(key) not in (None, but)), None)

    def total(self, key):
        return sum(centi(one[key]) for one in self.results() if one.get(key) is not None)

    def item(self):
        found = {one["item_id"] for one in self.results() if one.get("item_id")} or {fill.unit[5:] for fill in self.fills if fill.own}
        return found.pop() if len(found) == 1 else None

    def units(self, *keys, item=None):
        rows = [one for one in self.results() if item is None or one.get("item_id") in (None, item)]
        found = [value for value in (self.found(keys, [one]) for one in rows) if value is not None]
        found = found or [fill.units for fill in self.fills if fill.own and item in (None, fill.unit[5:])]
        return sum(map(int, found)) if found else None

    def waiting(self):
        for one in self.results():
            units, price, asked = one.get("quantity_listed"), one.get("price_each", self.args.get("price_each")), one.get("quantity")
            if units is None and asked is not None and one.get("order_id"):
                units = int(asked) - int(one.get("quantity_filled") or 0)
            worth = int(units) * centi(price) if units is not None and price is not None else None
            due = worth if one.get("remaining_escrowed") is None else centi(one["remaining_escrowed"])
            if worth is not None and self.causes & DESK and one.get("total_escrowed") is not None:
                due = centi(one["total_escrowed"]) - sum(centi(one.get(part) or 0) for part in ("total_spent", "escrow_refunded"))
            if due is not None:
                yield one.get("order_id"), *((due, 0) if worth is None or worth > due else (worth, due - worth))

    @property
    def placed(self):
        return {one.get("order_id") for one in self.results()} - {None} if self.done and self.causes & {*DESK, BID, ASK} else set()

    def ticket(self, one):
        name = one.get("order_id") or self.args.get("order_id")
        return None if name in ("all", "*") else name

    @property
    def revoked(self):
        return {self.ticket(one) for one in self.results()} - {None} if self.did(CANCEL) else set()

    @property
    def touched(self):
        return self.revoked | {name for name, _, _ in self.repriced()}

    def before(self, fill):
        return self.stage(fill) == BEFORE

    def stage(self, fill):
        each, prices = fill.worth // (fill.units or 1), {name: (old, new) for name, old, new in self.repriced()}
        old, new = prices.get(fill.order, (self.asked.get(fill.order) if fill.side == "buy" else None, None))
        if old in (None, each):
            return BEFORE if fill.order in self.touched else None
        return OLDER if each != new else None

    def asks(self):
        placed = {one["order_id"]: self.found(("price_each",), (one, self.args)) for one in self.results() if one.get("order_id")} if self.done and not self.revoked else {}
        return {**{name: centi(price) for name, price in placed.items() if price is not None}, **{name: new for name, _, new in self.repriced()}}

    def returned(self):
        return [(self.ticket(one), centi(one["returned_credits"])) for one in self.results() if one.get("returned_credits") is not None]

    def repriced(self):
        rows = [(self.ticket(one), centi(one.get("old_price") or 0), centi(one.get("new_price") or 0)) for one in self.results()] if self.done else []
        return [(name, old, new) for name, old, new in rows if old and new]

    def again(self, shown, at):
        payload = {key: value for key, value in self.event["payload_json"].items() if key != "events"}
        new = Fact(f"{shown}/{self.id}", at, self.received, self.evidence, {**self.event, "payload_json": payload})
        new.seen_at, new.message = self.at, self
        return new

    def order(self):
        digits = re.findall(r"\d+", self.id)
        return self.at, int(digits[-1]) if digits else 0, self.id


class Export:
    def __init__(self, file, last=None):
        head = file["export"][0]
        self.last, self.heads = last, [*(last.heads if last else []), head]
        self.snapshot = int(head["snapshot_ms"])
        self.end = min(int(head["until_ms"]) - 1, self.snapshot)
        self.start = int(head["books_ms"]) - 1
        self.follows(int(head["from_ms"]))
        whole(file)
        self.tables = joined(last.tables, file) if last else file
        self.late(int(head["from_ms"]) - 1, int(head["until_ms"]))
        self.register = last.register if last else Register()
        self.met = {**dict.fromkeys((leg["posting_id"] for leg in file["postings"]), self.snapshot), **(last.met if last else {})}
        self.received = {f"postgres:{row['seq']}": int(row["received_at_ms"]) for row in self.tables["game_facts"]}
        self.events = {row["event_id"]: row for row in self.tables["events"]}
        facts = []
        for id, row in self.events.items():
            with about(id):
                facts.append(Fact(id, int(row["at_ms"]), self.received.get(id, self.snapshot), id, row))
        self.asked, self.offers, self.owed = self.requests(facts), offers(facts), self.rents(facts)
        self.turns = [fact for fact in facts if fact.event["kind"] in TURNS]
        self.versions = collections.defaultdict(list)
        for row in self.tables["fact_interpretations"]:
            self.versions[row["source_group_id"]].append((int(row["interpretation_version"]), int(row["updated_at_ms"])))
        self.pilots = {}
        for row in self.tables["pilot_checkpoints"]:
            self.pilots[row["name"]] = self.pilots[row["pilot_id"]] = row["pilot_id"]
        self.facts, self.owner, self.before = {}, {}, {}
        self.tie()
        self.openings = self.opened()
        self.old = {row["account_id"][len(WALLET):] for row in file["balances"] if row["account_id"].startswith(WALLET) and int(row["opening_scaled"])}
        self.begin = self.start if self.old else self.start + HOUR
        self.joined = self.joiners()
        self.vouched = last.vouched if last else {}
        looks = (look for look in (*self.sights(), *self.stores(), *self.treasury()) if self.start < look.at <= self.end)
        self.looks = sorted(looks, key=lambda look: (look.at, look.id, list(look.places)))

    def follows(self, begin):
        need(self.start > 0, "the books have no beginning")
        if self.last is None:
            need(begin == self.start + 1, f"nobody exported the time from {self.start + 1} to {begin - 1}")
            return
        need(self.start == self.last.start, "two files belong to books that begin at different times")
        need(self.snapshot > self.last.snapshot, "two files were taken at the same moment")
        need(begin - 1 <= self.last.end, f"nobody exported the time from {self.last.end + 1} to {begin - 1}")
        need(self.end >= self.last.end, "a later file ends before the one it follows")

    def late(self, at, until):
        rest = summed(self.tables["balances"], "before_scaled", "within_scaled")
        for leg in self.tables["postings"]:
            if int(leg["at_ms"]) < until:
                rest[leg["account_id"], leg["unit"]] -= int(leg["delta_scaled"])
        rest = some(rest)
        if rest:
            account = min(rest)[0]
            need(self.last and at <= self.snapshot - KEPT, f"{account}: a change from before this file is in no file. Export again from an earlier hour")
            lines, group = collections.Counter(), f"late:{self.by_hand()}"
            blank = dict.fromkeys(TABLES["postings"]["columns"])
            for (account, unit), amount in rest.items():
                lines[unit] += 1
                self.tables["postings"].append({
                    **blank, "posting_id": f"{group}/{unit}/{lines[unit]}", "group_id": group, "at_ms": str(at), "unit": unit, "line_no": str(lines[unit]),
                    "account_id": account, "delta_scaled": str(amount), "basis": "audit_adjustment"})
            self.tables["postings"].sort(key=in_order)

    def by_hand(self):
        done = (int(row["at_ms"]) for row in self.tables["audit_actions"])
        return min((at for at in done if at > self.last.snapshot), default=self.snapshot)

    def opened(self):
        opening = some(summed(self.tables["balances"], "opening_scaled"))
        if self.last is None:
            return [(0, opening)]
        return self.last.openings if opening == self.last.openings[-1][1] else [*self.last.openings, (self.by_hand(), opening)]

    def opening(self, now):
        return [opening for since, opening in self.openings if since <= now][-1]

    def joiners(self):
        first = {}
        for leg in self.tables["postings"]:
            if leg["pilot_id"] in leg["account_id"].split(":"):
                first.setdefault(leg["pilot_id"], int(leg["at_ms"]))
        return {pilot: at for pilot, at in first.items() if at > self.begin and pilot not in self.old}

    def member(self, name, at):
        return name in self.pilots and self.joined.get(self.pilots[name], at) <= at

    def spelled(self, name):
        return self.pilots.get(name) or ODD.sub(lambda odd: "".join(f".{byte:02X}" for byte in odd[0].encode()), name)

    @staticmethod
    def rents(facts):
        owed = {}
        for fact in sorted(facts, key=Fact.order):
            with about(fact.id):
                owed |= {one["baseId"]: (fact.at, None if one.get("creditsOwed") is None else str(centi(one["creditsOwed"]))) for one in fact.told.get("facility_rent_warning", ())}
        return owed

    @staticmethod
    def requests(facts):
        asked = {}
        for fact in facts:
            if fact.request:
                asked[fact.request] = min(fact.since, asked.get(fact.request, fact.since))
        return asked

    def since(self, fact):
        return self.asked.get(fact.request, fact.since)

    def sights(self):
        for row in self.tables["sights"]:
            pilot = row["pilot_id"]
            cargo = {f"item:{item}": int(units) for item, units in row["cargo_json"].items()}
            yield Look(int(row["at_ms"]), row["event_id"], {
                f"wallet:{pilot}": {"cr": int(row["credits_centi"])}, f"tank:{pilot}": {"item:fuel": int(row["fuel"])}, f"hold:{pilot}": cargo})

    def stores(self):
        for row in self.tables["storage_observation_latest"]:
            if row["owner_id"] != "station":
                place = STORES[row["custody"]].format(base=row["base_id"], owner=row["owner_id"])
                yield Look(int(row["observed_at_ms"]), row["source_fact_id"], {place: {f"item:{item}": int(units) for item, units in row["quantities_json"].items()}})

    def treasury(self):
        total = self.openings[-1][1].get((TREASURY, "cr"), 0)
        held, looks = [(0, total)], {}
        for leg in self.tables["postings"]:
            if leg["account_id"] == TREASURY:
                at, total = int(leg["at_ms"]), total + int(leg["delta_scaled"])
                held.append((at, total))
                if leg["event_id"]:
                    looks[at] = leg["event_id"], total
        for at in {int(head["treasury_seen_ms"]) for head in self.heads if head["treasury_seen_ms"]} - set(looks):
            named = [id for id, event in self.events.items() if int(event["at_ms"]) == at and event["payload_json"].get("tool") == "spacemolt_faction"]
            looks[at] = min(named, default=f"treasury:{at}"), [amount for when, amount in held if when <= at][-1]
        for at, (id, amount) in looks.items():
            yield Look(at, id, {"treasury": {"cr": amount}})

    def tie(self):
        groups = collections.OrderedDict()
        for leg in self.tables["postings"]:
            groups.setdefault((int(leg["at_ms"]), leg["group_id"]), []).append(leg)
        controls = ("prior_cash_release:", "bounty_prior_settle:")
        for (at, group), legs in sorted(groups.items(), key=lambda one: one[0][1].startswith(controls)):
            self.balanced(group, legs)
            fact, since = self.caused(at, group)
            for leg in legs:
                basis = leg["basis"]
                self.register.find(leg["account_id"], leg["unit"])
                need(basis in self.register.bases, f"{group}: unknown basis {basis}")
                need(basis == "nrv_mark" or self.register.bases[basis], f"{group}: rows with basis {basis} are no books")
                other, known = leg["event_id"], since
                if known is None and other in self.received and other != fact.evidence:
                    known = self.received[other]
                known = known and min(known, self.met[leg["posting_id"]])
                fact.legs.append((known, {**leg, "amount": int(leg["delta_scaled"])}))
                self.owner[leg["posting_id"]] = fact
        rest = [Fact(id, int(event["at_ms"]), self.received[id], id, event) for id, event in self.events.items() if id in self.received and id not in self.facts]
        both, prices = [*self.facts.values(), *rest], {}
        self.faction_orders, self.pilot_orders = ({order for fact in both if fact.causes & names for order in fact.placed} for names in (DESK, {BID, ASK}))
        sooner = list(self.sooner(both))
        rest += sooner
        for fact in sorted((*both, *sooner), key=Fact.order):
            fact.asked = {fill.order: prices.get(fill.order) for fill in fact.fills}
            prices.update({**fact.asks(), **dict.fromkeys(fact.revoked, ENDED)})
        for fact in rest:
            if fact.sunk or fact.causes & (FLIGHTS | HEARD) or fact.works or fact.unread or {order for order, _, _ in fact.repriced()} - self.pilot_orders:
                self.facts[fact.id] = fact
        for id, at in self.before.items():
            if id in self.facts:
                self.facts[id].at = min(at, self.facts[id].at)

    def sooner(self, facts):
        seen = sorted({(int(leg["at_ms"]), leg["event_id"]) for leg in self.tables["postings"] if leg["account_id"] == TREASURY and leg["event_id"]})
        for fact in facts:
            shown = [(at, id) for at, id in seen if self.since(fact) <= at < fact.at] if fact.late and {order for order, _, _ in fact.repriced()} - self.pilot_orders else []
            if shown:
                at, id = shown[0]
                yield fact.again(id, at - 1)
                fact.details = {}

    @staticmethod
    def balanced(group, legs):
        sums = collections.Counter()
        for leg in legs:
            sums[leg["unit"]] += int(leg["delta_scaled"])
        wrong = sorted(unit for unit, total in sums.items() if total)
        need(not wrong, f"{group}: {', '.join(wrong)} does not add up to zero")

    def caused(self, at, group):
        head, _, tail = group.partition("|")
        kind, _, rest = head.partition(":")
        if kind == "postgres":
            need(head in self.received, f"{group}: its fact is not in the export")
            need(not tail or tail.startswith("suspense:") or re.fullmatch(r"v\d+", tail), f"{group}: unknown kind of group")
            return self.fact(head, at, self.received[head], head), self.reread(head, int(tail[1:])) if tail.startswith("v") else None
        if kind == "station-storage":
            source = "postgres:" + rest.rsplit(":", 1)[1]
            if tail:
                self.before[tail] = min(at, self.before.get(tail, at))
            known = self.received.get(tail, self.snapshot) if tail else None
            return self.fact(head, at, self.received.get(source, self.snapshot), source), known
        if kind == "station_ppe":
            action = rest.rsplit(":", 1)[1]
            clocks = [int(row["at_ms"]) for row in self.tables["audit_actions"] if row["action_id"] == action]
            return self.fact(head, at, max(clocks, default=self.snapshot)), None
        if kind in ("prior_cash_open", "bounty_prior_accrual"):
            return self.fact(group.replace("|", "/"), at, self.clock(kind, group)), None
        if kind == "late":
            return self.fact(group, at, int(rest)), None
        need(kind in ("prior_cash_release", "bounty_prior_settle"), f"{group}: unknown kind of group")
        named = re.match(r"postgres:\d+", rest)
        source = self.facts.get(named and named[0]) if kind == "prior_cash_release" else self.owner.get(group.rsplit(":", 1)[1])
        known = self.clock(kind, group)
        return (source, known) if source else (self.fact(group.replace("|", "/"), at, known), None)

    def fact(self, id, at, received, evidence=None):
        if id not in self.facts:
            self.facts[id] = Fact(id, at, received, evidence, self.events.get(evidence))
        return self.facts[id]

    def clock(self, kind, group):
        tool = next(tool for start, tool in CONTROLS.items() if kind.startswith(start))
        named = [row for row in self.tables["audit_actions"] if row["tool"] == tool]
        exact = [row for row in named if f"{group}:".startswith(f"{kind}:{row['args_json'].get('sourceGroupId')}:")]
        return max((int(row["at_ms"]) for row in exact or named), default=self.snapshot)

    def reread(self, group, version):
        later = [one for one in self.versions[group] if one[0] >= version]
        need(later, f"{group}|v{version}: nobody says when it was read again")
        return min(later)[1]

    def times(self):
        return sorted({*(known for fact in self.facts.values() for known, _ in fact.legs if known is not None), *(since for since, _ in self.openings)})
