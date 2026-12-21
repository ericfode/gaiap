"""Reads a gaiap-ecdysis/1 export and ties every posting to the fact that caused it and the time it became known."""
import collections
import json
import re
from decimal import Decimal
from pathlib import Path

REGISTER = Path(__file__).resolve().parent.parent / "accounts.json"
NAME = re.compile(r"[A-Za-z0-9:_./-]{1,192}")
CONTROLS = {"prior_cash": "reclassify_prior_cash", "bounty": "reclassify_detention_bounties"}
FLIGHTS = {"spacemolt_ship/switch_ship", "spacemolt_ship/scrap_ship", "spacemolt_ship/sell_ship_to_order"}
SUNK, SCUTTLED = {"ship_lost", "player_died"}, {"spacemolt/self_destruct", "spacemolt_battle/self_destruct"}
TREASURY, STORES = "asset:faction_treasury", {"lockbox": "{base}", "bunker": "bunker:{base}", "personal_storage": "locker:{base}:{owner}"}
Look = collections.namedtuple("Look", "at id places")
PEERS = ("counterpartyPilotId", "seller", "partner_id", "target_id", "counterparty_id", "from_player_id", "to_player_id", "player_id", "shipper", "carrier")


class Refused(Exception):
    pass


def need(holds, text):
    if not holds:
        raise Refused(text)


def centi(value):
    return int((Decimal(value) * 100).to_integral_value(rounding="ROUND_HALF_UP"))


def read(path):
    tables = collections.defaultdict(list)
    order = []
    with open(path) as lines:
        for at, line in enumerate(lines, 1):
            try:
                row = json.loads(line, parse_float=Decimal)
            except ValueError as why:
                raise Refused(f"line {at}: {why}") from why
            need(isinstance(row, dict) and set(row) == {"table", "row"}, f"line {at}: a line holds a table and a row")
            tables[row["table"]].append(row["row"])
            order.append(row["table"])
    need(order and order[0] == "export", "the file does not start with its export line")
    need(tables["export"][0]["format"] == "gaiap-ecdysis/1", "unknown export version")
    need(order[-1] == "end" and len(tables["end"]) == 1, "the file has no end line, so it is cut short")
    for name, count in tables["end"][0].items():
        if not name.endswith("_in_other_epochs"):
            need(len(tables[name]) == int(count), f"{name}: {len(tables[name])} rows, but the end line says {count}")
    need(not int(tables["end"][0]["postings_in_other_epochs"]), "the export leaves out postings of other epochs, so its balances do not add up. Export every epoch")
    return tables


class Register:
    def __init__(self):
        book = json.loads(REGISTER.read_text())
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
        self.legs = []
        payload = self.event.get("payload_json") or {}
        later = payload.get("detail") or {} if payload.get("signal") == "command_resolved" else {}
        asked = payload if payload.get("tool") else later
        self.seen = {one["name"]: one.get("detail") or {} for one in payload.get("events") or []}
        self.details = asked.get("details") or {}
        self.args = payload.get("args") or {}
        self.pilot = self.event.get("pilot_id")
        self.place = self.event.get("base_id") or self.event.get("poi_id") or self.event.get("system_id")
        self.causes = {self.event.get("kind"), *self.seen, f"{asked.get('tool')}/{asked.get('action')}"}
        self.done = asked.get("outcome") in (None, "ok", "acknowledged")

    @property
    def sunk(self):
        if self.causes & SUNK or self.done and self.causes & SCUTTLED:
            return "casualty"
        return "capture" if self.pilot and (self.seen.get("ship_captured") or {}).get("formerOwnerId") == self.pilot else None

    def results(self):
        return [one for one in self.details.get("results") or [self.details] if isinstance(one, dict)]

    def named(self, *keys):
        return self.found(keys, (*self.results(), self.details, *self.seen.values(), self.args))

    def proven(self, *keys):
        return self.found(keys, (*self.results(), self.details, *self.seen.values()))

    def other(self, *keys):
        return self.found((*keys, *PEERS), (*self.results(), self.details, *self.seen.values(), self.args), self.pilot)

    @staticmethod
    def found(keys, places, but=None):
        return next((place[key] for key in keys for place in places if place.get(key) not in (None, but)), None)

    def total(self, key):
        return sum(centi(one[key]) for one in self.results() if one.get(key) is not None)

    def order(self):
        digits = re.findall(r"\d+", self.id)
        return self.at, int(digits[-1]) if digits else 0, self.id


class Export:
    def __init__(self, tables):
        self.tables = tables
        head = tables["export"][0]
        self.start, self.end, self.snapshot = int(head["from_ms"]) - 1, int(head["until_ms"]) - 1, int(head["snapshot_ms"])
        need(self.start > 0, "the window has no start")
        self.register = Register()
        self.received = {f"postgres:{row['seq']}": int(row["received_at_ms"]) for row in tables["game_facts"]}
        self.events = {row["event_id"]: row for row in tables["events"]}
        self.reread = {row["source_group_id"]: int(row["updated_at_ms"]) for row in tables["fact_interpretations"]}
        self.pilots = {}
        for row in tables["pilot_checkpoints"]:
            self.pilots[row["name"]] = self.pilots[row["pilot_id"]] = row["pilot_id"]
        self.facts, self.owner, self.before = {}, {}, {}
        self.tie()
        for id, event in self.events.items():
            if id in self.received and id not in self.facts:
                fact = Fact(id, int(event["at_ms"]), self.received[id], id, event)
                if fact.sunk or fact.causes & FLIGHTS:
                    self.facts[id] = fact
        for id, at in self.before.items():
            if id in self.facts:
                self.facts[id].at = min(at, self.facts[id].at)
        self.vouched = {}
        looks = (look for look in (*self.sights(), *self.stores(), *self.treasury()) if self.start < look.at <= min(self.end, self.snapshot))
        self.looks = sorted(looks, key=lambda look: (look.at, look.id, list(look.places)))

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
        total = sum(int(row["before_scaled"]) for row in self.tables["balances"] if row["account_id"] == TREASURY)
        readings = collections.OrderedDict()
        for leg in self.tables["postings"]:
            if leg["account_id"] == TREASURY:
                total += int(leg["delta_scaled"])
                readings[int(leg["at_ms"])] = leg["event_id"], total
        last = int(self.tables["export"][0]["treasury_seen_ms"] or 0)
        named = [id for id, event in self.events.items() if int(event["at_ms"]) == last and event["payload_json"].get("tool") == "spacemolt_faction"]
        readings.setdefault(last, (min(named, default=f"treasury:{last}"), total))
        for at, (id, amount) in readings.items():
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
                need(basis in self.register.bases, f"{group}: unknown basis {basis}")
                need(basis == "nrv_mark" or self.register.bases[basis], f"{group}: rows with basis {basis} are no books")
                other, known = leg["event_id"], since
                if known is None and "|" not in group and other in self.received and other != fact.evidence:
                    known = self.received[other]
                fact.legs.append((known, {**leg, "amount": int(leg["delta_scaled"])}))
                self.owner[leg["posting_id"]] = fact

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
            again = tail.startswith("v")
            need(not again or head in self.reread, f"{group}: nobody says when it was read again")
            return self.fact(head, at, self.received[head], head), self.reread[head] if again else None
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
        need(kind in ("prior_cash_release", "bounty_prior_settle"), f"{group}: unknown kind of group")
        source = self.facts.get(rest) if kind == "prior_cash_release" else self.owner.get(group.rsplit(":", 1)[1])
        known = self.clock(kind, group)
        return (source, known) if source else (self.fact(group.replace("|", "/"), at, known), None)

    def fact(self, id, at, received, evidence=None):
        if id not in self.facts:
            self.facts[id] = Fact(id, at, received, evidence, self.events.get(evidence))
        return self.facts[id]

    def clock(self, kind, group):
        tool = next(tool for start, tool in CONTROLS.items() if kind.startswith(start))
        named = [row for row in self.tables["audit_actions"] if row["tool"] == tool]
        exact = [row for row in named if (row["args_json"].get("sourceGroupId") or "?") in group]
        return max((int(row["at_ms"]) for row in exact or named), default=self.snapshot)

    def times(self):
        return sorted({known for fact in self.facts.values() for known, _ in fact.legs if known is not None})
