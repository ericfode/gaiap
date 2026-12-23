"""Write rows of ecdysis from short lines, run gaiap on them, and lay the books beside the balances of ecdysis."""

import json
import re
import subprocess
from collections import Counter, defaultdict

PROGRAM, HOUR = "gaiap", 3_600_000
START = 1_800_000_000_000
SHORT = {
    "wallet": "asset:pilot_wallet:{who}", "treasury": "asset:faction_treasury", "bids": "asset:escrow:pilot:{who}", "nobody": "equity:unattributed", "before": "equity:opening_balance",
    "hold": "stock:pilot_cargo:{who}", "tank": "stock:ship_tank:{who}", "locker": "stock:pilot_storage:{who}:{base}", "asks": "stock:market_escrow:{who}:{base}",
    "shelf": "stock:lockbox:{base}", "bunker": "stock:bunker:{base}",
}
PLACES = {
    "stock:pilot_cargo:W": "hold:W", "stock:ship_tank:W": "tank:W", "stock:pilot_storage:W:B": "locker:B:W", "stock:self_transfer:B": "locker:B:pilot-1", "stock:lockbox:B": "B", "stock:bunker:B": "bunker:B",
    "stock:drone_bay": "drone-bays", "stock:drone_field": "drones-out", "stock:market_escrow:W:B": "asks:B:W", "stock:faction_market_escrow:B": "asks:B:faction", "stock:shipping_transit:B": "shipment",
    "stock:commission_materials": "commission", "stock:faction_mission_escrow": "mission", "stock:gift_transit:B": "gift", "stock:fleet_trade_transit:B": "gift", "stock:craft_wip:B": "job",
    "asset:pilot_wallet:W": "wallet:W", "asset:faction_treasury": "treasury", "asset:faction_treasury:W": "treasury:W", "asset:treasury_clearing": "treasury", "asset:transfer_control_in:treasury": "treasury",
    "asset:transfer_control_out:treasury": "treasury", "asset:transfer_control_in:fleet": "gift", "asset:transfer_control_out:fleet": "gift", "asset:cash:restricted_reserve": "prior-cash",
    "asset:escrow:pilot:W": "bids:W", "asset:escrow:faction": "bids:faction", "asset:ship_buy_order_escrow": "ship-bids", "asset:shipping_escrow": "shipment", "asset:faction_mission_escrow": "mission",
    "asset:ship_commission": "commission", "asset:tax_prepayment": "tax-ahead", "asset:faction_tax_prepaid": "tax-ahead", "liability:payable:tax_and_bounty": "bounties",
}
LINE = ["to", "as", "metric", "item", "units", "place", "lot"]
USUAL = (("@", "place", "aurora", "-"), ("#", "purpose", "trade", "-"), ("", "actor", "pilot-1", "nobody"))
OURS = ("asset:cash", "asset:restricted", "asset:advance:tax", "liability:payable", "held:")
ORDER = ("export", "game_epochs", "balances", "pilot_checkpoints", "sights", "storage_observation_latest", "orders", "order_revisions", "postings", "events", "rollup_revision_pilot_hourly",
         "order_cycles", "rollup_base_hourly", "combat_conflicts", "market_books", "end")
WHEN = {"sights": "at_ms", "storage_observation_latest": "observed_at_ms", "postings": "at_ms", "events": "at_ms", "rollup_revision_pilot_hourly": "bucket_start_ms", "order_cycles": "ended_at_ms",
        "rollup_base_hourly": "bucket_start_ms", "combat_conflicts": "last_event_at_ms", "market_books": "observed_at_ms"}
ONE = {"sights": ["pilot_id"], "storage_observation_latest": ["base_id", "custody", "owner_id"], "market_books": ["base_id"],
       "rollup_revision_pilot_hourly": ["bucket_start_ms", "order_revision_id", "pilot_id"], "rollup_base_hourly": ["bucket_start_ms", "base_id"]}
BACK = {"storage_observation_latest": START, "market_books": START, "rollup_revision_pilot_hourly": 24 * HOUR, "rollup_base_hourly": 24 * HOUR}


class World:
    def __init__(self, text="", hours=1):
        self.cut, self.until, self.treasury = None, START + hours * HOUR, None
        self.tables, self.hidden, self.lines, self.apart, self.wanted, self.asks, self.opened = defaultdict(list), [], Counter(), Counter(), [], [], []
        self.tables["game_epochs"].append({"epoch_id": "epoch:1.0.0:1", "started_at_ms": 1})
        for pilot, name in (("pilot-1", "pilot-1"), ("pilot-2", "pilot-2"), ("pilot-3", None)):
            self.tables["pilot_checkpoints"].append({"pilot_id": pilot, "name": name})
        for line in text.splitlines():
            if line.strip():
                self.say(line)

    def say(self, line):
        head, brace, tail = line.partition("{")
        given, words = json.loads(brace + tail) if brace else {}, head.split()
        first = words[0]
        if first in "=?^":
            {"=": self.wanted, "?": self.asks, "^": self.opened}[first].append(line[1:].strip())
        elif line.startswith("  "):
            self.detail(first, words, given)
        elif first == "had":
            for amount, name, place in map(str.split, head[4:].split(", ")):
                self.post(START - 1, "opening", amount, name, "before", place, basis="starter_capital")
        elif first in ("hidden", "between"):
            self.hidden += [(first == "between", self.leg(START, "", words[2], account, sign * int(words[1]))) for account, sign in ((words[3], -1), (words[5], 1))]
        elif first == "cut":
            self.cut, self.until = START + int(words[1]) * HOUR, START + int(words[2]) * HOUR
        elif first == "until":
            self.until = START + int(words[1]) * HOUR
        elif first == "treasury":
            self.treasury = START + int(words[1]) * 1000
        elif first == "apart":
            self.apart[words[1], unit(words[2])] += int(words[3])
        elif first == "book":
            self.tables["market_books"].append({"base_id": words[1], "observed_at_ms": START + int(words[2]) * 1000, "book_json": given})
        elif first == "look":
            self.tables["sights"].append({"pilot_id": words[2], "event_id": f"postgres:{len(self.tables['events'])}", "at_ms": START + int(words[1]) * 1000, "credits_centi": str(given["credits"]),
                                          "fuel": str(given["fuel"]), "cargo_json": {item: str(amount) for item, amount in given.get("cargo", {}).items()}})
        elif first == "shelf":
            self.tables["storage_observation_latest"].append({"base_id": words[2], "custody": words[3], "owner_id": words[4], "observed_at_ms": START + int(words[1]) * 1000,
                                                              "source_fact_id": f"look:{words[1]}", "quantities_json": {item: str(amount) for item, amount in given.items()}})
        elif first == "row":
            self.tables[words[1]].append(given)
        elif first == "hour":
            self.tables["rollup_revision_pilot_hourly"].append({"bucket_start_ms": START + int(words[1]) * HOUR, "order_revision_id": f"{words[3]}-r1", "order_id": words[3], "pilot_id": words[2],
                                                                "assigned_berth_ms": int(words[4]) * 1000, "active_socket_ms": int(words[5]) * 1000, "tokens_total": given.get("tokens", 0),
                                                                "direct_cash_usd_micro": given.get("usd", 0)})
        elif first == "order":
            self.order(words[1], **given)
        else:
            self.fact(words, given)

    def order(self, name, title=None, kind="revenue", parent=None, status="active", pilots=None, credits=None, given=0, ended=None, flows=(), made=None):
        at = lambda second: None if second is None else START + second * 1000
        self.tables["orders"].append({"order_id": name, "parent_order_id": parent, "title": name if title is None else title, "kind": kind, "status": status, "budget_pilots": pilots, "budget_cr_scaled": credits,
                                      "given_by": "lantern-leader", "given_at_ms": at(given), "ended_at_ms": at(ended), "withdrawn_at_ms": None})
        for number, (state, created, *active) in enumerate(made or [("incumbent", given, given)], 1):
            self.tables["order_revisions"].append({"order_id": name, "order_revision_id": f"{name}-r{number}", "status": state, "created_by": "lantern-leader", "created_at_ms": at(created),
                                                   "activated_at_ms": at(active[0]) if active else None, "flows_json": list(flows)})

    def fact(self, words, given):
        self.at = {"at": START + int(float(words[0]) * 1000), "who": "pilot-1", "base": "aurora", "order": "trade"}
        kind, late, lost, payload, ship = "command", False, False, {}, "hauler"
        for word in words[1:]:
            if word.startswith("pilot-") or word == "nobody":
                self.at["who"] = None if word == "nobody" else word
            elif word[0] == "@":
                self.at["base"] = word[1:].strip("-") or None
            elif word[0] == "#":
                self.at["order"] = word[1:].strip("-") or None
            elif word.startswith("ship="):
                ship = word[5:].strip("-") or None
            elif word.startswith("req="):
                payload["requestId"] = word[4:]
            elif word in ("late", "lost"):
                late, lost = word == "late", word == "lost"
            elif "/" in word:
                payload.update(zip(("tool", "action"), word.split("/")), outcome="ambiguous" if lost else "ok", details=given)
            else:
                kind, payload = word, {**payload, **given}
        if late:
            payload = {"signal": "command_resolved", "detail": payload}
        self.payload, self.answer = payload, payload["detail"] if late else payload
        self.group = f"postgres:{len(self.tables['events']) + 1}"
        self.tables["events"].append({"event_id": self.group, "at_ms": self.at["at"], "kind": kind, "order_id": self.at["order"], "pilot_id": self.at["who"], "base_id": self.at["base"],
                                      "system_id": None if kind == "read" else "dawn", "poi_id": self.at["base"], "ship_class": ship, "payload_json": payload})

    def detail(self, first, words, given):
        if first == "hears":
            self.payload.setdefault("events", []).append({"name": words[1], "detail": given})
        elif first == "args":
            self.answer["args"] = given
        elif first == "with":
            self.answer.update(given)
        elif first == "in":
            self.group = words[1].replace("N", str(len(self.tables["events"])))
        elif first == "legs":
            for account, amount in zip(words[2::2], words[3::2]):
                self.tables["postings"].append(self.leg(self.at["at"], self.group, words[1], account, int(amount)))
        else:
            basis, words = ("cash_realized", words) if first.isdigit() else (first, words[1:])
            self.post(self.at["at"], self.group, words[0], words[1], words[2], words[4], basis, words[5][1:] if len(words) > 5 else None)

    def post(self, at, group, amount, name, source, target, basis="cash_realized", root=None):
        for account, sign in ((source, -1), (target, 1)):
            self.tables["postings"].append(self.leg(at, group, name, account, sign * int(amount), basis, root))

    def leg(self, at, group, name, account, amount, basis="cash_realized", root=None):
        here = getattr(self, "at", {"who": "pilot-1", "base": "aurora", "order": None})
        short, _, other = account.partition(":")
        if short in SHORT:
            named = {"who": here["who"] or "pilot-1", "base": here["base"] or "aurora"}
            if other:
                named["base" if short in ("shelf", "bunker") else "who"] = other
            account = SHORT[short].format(**named)
        if name != "cr":
            account += f":{name}"
        self.lines[group, name] += 1
        return {"posting_id": sum(self.lines.values()), "group_id": group, "at_ms": at, "unit": unit(name), "line_no": self.lines[group, name] - 1, "account_id": account, "delta_scaled": amount,
                "order_id": here["order"], "base_id": here["base"], "pilot_id": here["who"], "basis": basis, "suspense_root_id": root}

    def files(self):
        return [self.rows()] if self.cut is None else [self.rows(until=self.cut), self.rows(self.cut)]

    def rows(self, since=START, until=None):
        until = until or self.until
        out, sums = defaultdict(list), defaultdict(lambda: [0, 0])
        for leg in self.tables["postings"] + [leg for later, leg in self.hidden if since > START or not later]:
            if leg["at_ms"] < until:
                sums[leg["account_id"], leg["unit"], leg["basis"]][leg["at_ms"] >= since] += leg["delta_scaled"]
        for name, rows in self.tables.items():
            out[name] = [row for row in rows if name not in WHEN or since - BACK.get(name, 0) <= row[WHEN[name]] < until]
            if name in ONE:
                first = name.startswith("rollup") and since == START
                last = {tuple(row[key] for key in ONE[name]): row for row in (reversed(out[name]) if first else out[name])}
                out[name] = [last[key] for key in sorted(last)]
        out["events"].sort(key=lambda row: (row["at_ms"], row["event_id"]))
        out["postings"].sort(key=lambda row: (row["at_ms"], row["group_id"], row["unit"], row["line_no"]))
        out["balances"] = [{"account_id": key[0], "unit": key[1], "basis": key[2], "before_scaled": sum_[0], "within_scaled": sum_[1]} for key, sum_ in sorted(sums.items())]
        out["export"] = [{"format": "gaiap-ecdysis/1", "from_ms": since, "until_ms": until, "snapshot_ms": until, "treasury_seen_ms": self.treasury}]
        out["end"] = [{name: len(out[name]) for name in ("postings", "events")}]
        return "".join(json.dumps({"table": name, "row": row}, separators=(",", ":")) + "\n" for name in ORDER for row in out[name])


def unit(name):
    return name if name == "cr" else f"item:{name}"


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def ran(*words):
    done = subprocess.run([PROGRAM, *map(str, words)], text=True, capture_output=True)
    if done.returncode:
        raise AssertionError(done.stderr.strip() or f"exit {done.returncode}")
    return done.stdout


class Books:
    def __init__(self, folder, files, entity="lantern", own=None):
        self.folder = folder
        self.said = ran("import", *files, "--entity", entity, "--out", folder, *(["--policy", own] if own else []))
        self.events, self.policy, asked = lines(folder / "events.ndjson"), json.loads((folder / "policy.json").read_text()), json.loads((folder / "questions.json").read_text())
        self.questions, self.early = asked["questions"], asked["notCountedYet"]
        journal = ran("book", folder / "events.ndjson", folder / "policy.json")
        (folder / "journal.ndjson").write_text(journal)
        self.journal = [json.loads(line) for line in journal.splitlines()]

    def told(self, opening=False):
        return [short(event) for event in self.events if event["id"].startswith("opening") == opening]

    def asked(self):
        rows = [row for row in self.questions if row["what"] != "nobody knows a price for this old stock"]
        return [" ".join([second(row["sinceMs"]), row["place"] or "-", *marks({"actor": row["whom"]}, USUAL[2:])]) + f": {row['what']}: " + " ".join(row[key] for key in ("amount", "units", "item") if row[key] is not None) for row in rows]

    def rules(self, *names):
        when = lambda key, value: second(value) if key.endswith(("atMs", "tiveMs", "ttedMs", "fromMs", "toMs", "ByMs")) else dated(value)
        dated = lambda value: {key: when(key, one) for key, one in value.items()} if isinstance(value, dict) else list(map(dated, value)) if isinstance(value, list) else value
        rows = [(name, row) for name in names if name in self.policy for row in (self.policy[name] if isinstance(self.policy[name], list) else [self.policy[name]])]
        return [f"{name} " + " ".join(f"{key}({shown(value)})" for key, value in dated(row).items()) for name, row in rows]

    def sums(self, by=lambda entry, end: ()):
        sums = Counter()
        for entry in self.journal:
            for move in entry["moves"]:
                if move["unit"] == "cr":
                    for sign, end in ((-1, move["from"]), (1, move["to"])):
                        sums[(end["account"], *by(entry, {**entry["at"], **end}))] += sign * int(move["amount"])
        return Counter({key if len(key) > 1 else key[0]: amount for key, amount in sums.items() if amount})

    def held(self):
        sums, off, custody = Counter(), Counter(), {}
        for event in self.events:
            if event["kind"] == "begin" and event["data"]["as"] == "custody":
                custody[event["at"]["lot"]] = "hold:" + event["at"].get("actor", "")
        for entry in self.journal:
            for move in entry["moves"]:
                for sign, end, other in ((-1, move["from"], move["to"]), (1, move["to"], move["from"])):
                    account, here = end["account"], {**entry["at"], **end}
                    if not account.startswith(OURS) or account == "held:service" or not move["unit"].startswith("item:" if account.startswith("held:") else "cr"):
                        continue
                    lot = None if account in ("asset:cash", "held:free") else here.get("lot")
                    place = here.get("place") if not lot else custody.get(lot) or (lot if lot.startswith(("bids:", "asks:")) else lot.split(":")[0])
                    amount = sign * int(move["amount"])
                    sums[place, move["unit"]] += amount
                    gap = other["account"] in ("in:found", "out:missing") or other["account"].startswith("equity:unidentified")
                    if gap and (entry["kind"] != "gap" or entry["id"].endswith("/lacked")):
                        off[place, move["unit"]] += amount
        for row in self.early:
            place = row["place"] if row["place"].split(":")[0] in ("wallet", "hold", "tank", "locker", "bunker", "bids", "asks") else row["place"].split(":")[0]
            off[place, unit(row["item"] or "cr")] += int(row["units"] or row["amount"])
        return Counter({key: sums[key] - off[key] for key in {*sums, *off}})

    def apart(self, rows):
        theirs, ours = Counter(), self.held()
        for line in rows.splitlines():
            one = json.loads(line)
            if one["table"] == "balances":
                row = one["row"]
                place = home(row["account_id"], row["unit"])
                if place:
                    theirs[place, row["unit"]] += row["before_scaled"] + row["within_scaled"]
        return {key: ours[key] - theirs[key] for key in {*ours, *theirs} if ours[key] != theirs[key]}


def home(account, name):
    parts = account.split(":")[:-1] if name != "cr" else account.split(":")
    for pattern, place in PLACES.items():
        own = pattern.split(":")
        if len(own) == len(parts) and all(a in "WB" or a == b for a, b in zip(own, parts)):
            holes = {a: re.sub(r"[^\w:/-]", lambda odd: f".{ord(odd[0]):02X}", b) for a, b in zip(own, parts) if a in "WB"}
            return re.sub(r"\b[WB]\b", lambda found: holes.get(found[0], found[0]), place)
    return None


def ordered(value):
    if isinstance(value, dict):
        return {key: ordered(value[key]) for key in sorted(value, key=lambda key: LINE.index(key) if key in LINE else len(LINE))}
    return list(map(ordered, value)) if isinstance(value, list) else value


def shown(value):
    if isinstance(value, dict):
        return " ".join(map(shown, value.values()))
    if isinstance(value, list):
        return ", ".join(map(shown, value))
    return "?" if value is None else "yes" if value is True else str(value)


def second(text):
    return f"{(int(text) - START) / 1000:.3f}".rstrip("0").rstrip(".")


def marks(at, usual):
    return [mark + (none if at.get(key) is None else at[key]) for mark, key, own, none in usual if at.get(key) != own]


def short(event):
    at, seen, own, opening = event["at"], event["evidence"], event["id"].split("/")[0], event["id"].startswith("opening")
    where = marks(at, [(mark, key, None, "") for mark, key, _, _ in USUAL] if opening else USUAL)
    words = [second(event["effectiveMs"]), *where, event["kind"], at.get("lot"), f"<{at['party']}>" if "party" in at else None]
    data = {**event["data"], **({} if seen == ([] if opening else [own]) else {"seen": [*seen, *([second(event["observedMs"])] if event["observedMs"] else [])]})}
    return " ".join([word for word in words if word] + [f"{key}({shown(ordered(value))})" for key, value in data.items()])
