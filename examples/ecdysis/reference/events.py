"""Tells the story again at every moment something new became known, and turns the differences into revisions."""
import collections

import policy
from export import HOUR, Export
from story import Story

FIELDS = ("kind", "effectiveMs", "observedMs", "evidence", "at", "data")


class Teller:
    def __init__(self):
        self.export, self.story, self.known = None, None, -1
        self.chains, self.roots, self.events, self.periods = {}, {}, [], []

    def read(self, file):
        self.export = export = Export(file, self.export)
        if export.last is None:
            export.vouched = Story(export, 0).vouched()
        beside = dict([*worked(export), *fought(export)])
        for now in sorted({self.known + 1, *(time for time in export.times() if time > self.known)}):
            self.story = Story(export, now)
            self.compare({**self.story.events, **beside}, now)
        self.known = max(export.snapshot, *(event["admittedMs"] for event in self.events))
        self.periods.append(self.period())

    def compare(self, told, start):
        reasons = collections.Counter()
        for id, event in told.items():
            for fact in event["evidence"] if id not in self.chains else ():
                reasons[fact] = max(reasons[fact], event["known"])

        def since(event):
            return max([start, *(reasons[fact] for fact in event["evidence"])]) if event["known"] <= start else start

        for id, event in told.items():
            event, now = {**event, "data": renamed(event["data"], self.roots)}, since(event)
            old = self.chains.get(id)
            if old and old["kind"] != "void":
                if all(old[field] == event[field] for field in FIELDS):
                    continue
                if (old["kind"], old["effectiveMs"]) != (event["kind"], event["effectiveMs"]):
                    old = self.link(id, taken_back(old, now), now)
            if old and old["kind"] == "void":
                self.roots[id] = f"{self.roots.get(id, id)}/again"
                del self.chains[id]
            self.link(id, event, now)
        for id, old in list(self.chains.items()):
            if id not in told and old["kind"] != "void":
                self.link(id, taken_back(old, since(old)), start)

    def link(self, id, event, now):
        old, name = self.chains.get(id), self.roots.get(id, id)
        admitted = max(event["known"], now, event["observedMs"] or 0, event["effectiveMs"], old["admittedMs"] if old else 0)
        revision = old["revision"] + 1 if old else 1
        name = name if not old else f"{name}/void" if event["kind"] == "void" else f"{name}/v{revision}"
        self.chains[id] = {**event, "id": name, "admittedMs": admitted, "revision": revision, "corrects": old["id"] if old else None}
        self.events.append(self.chains[id])
        return self.chains[id]

    def period(self):
        last = self.periods[-1] if self.periods else None
        same = last and last["toMs"] == self.export.end
        start = self.export.start if last is None else last["fromMs"] if same else last["toMs"]
        return {"fromMs": start, "toMs": self.export.end, "knownByMs": self.known}


def taken_back(event, now):
    return {**event, "kind": "void", "data": {}, "known": now}


def renamed(value, roots):
    if isinstance(value, dict):
        return {key: roots.get(inner, inner) if key == "of" else renamed(inner, roots) for key, inner in value.items()}
    return [renamed(inner, roots) for inner in value] if isinstance(value, list) else value


def plain(id, kind, at, evidence, dims, data, known):
    dims = {key: value for key, value in dims.items() if value is not None}
    return id, {"kind": kind, "effectiveMs": at, "observedMs": at, "evidence": evidence, "at": dims, "data": data, "known": known}


def worked(export):
    for row in export.tables["rollup_revision_pilot_hourly"]:
        start, order, pilot, active = int(row["bucket_start_ms"]), row["order_id"], row["pilot_id"], int(row["active_socket_ms"])
        spans = (("work", active), ("offline", int(row["assigned_berth_ms"]) - active))
        data = {"time": [{"as": name, "amount": str(amount)} for name, amount in spans if amount > 0]}
        spent = [{"unit": unit, "amount": row[key]} for unit, key in (("tokens", "tokens_total"), ("micro_usd", "direct_cash_usd_micro")) if int(row[key])]
        if spent:
            data["spent"] = spent
        if any(data.values()):
            id = f"hour:{start}:{row['order_revision_id']}:{pilot}"
            yield plain(id, "work", start, [id], {"purpose": order, "actor": pilot}, data, min(start + HOUR - 1, export.snapshot))
    for row in export.tables["order_cycles"]:
        at, name = int(row["ended_at_ms"]), "washouts" if row["is_washout"] else "cycles"
        known = export.received.get(row["cycle_id"], at)
        yield plain(f"{row['cycle_id']}/cycle", "achieve", at, [row["cycle_id"]], {"purpose": row["order_id"], "actor": row["pilot_id"]},
                    {"results": [{"metric": name, "amount": "1"}]}, known)


def fought(export):
    counts = {"enemy_kills": "enemy-kills", "friendly_losses": "ships-lost", "ships_captured": "ships-taken", "ships_lost_to_capture": "ships-taken-from-us"}
    for row in export.tables["combat_conflicts"]:
        if row["status"] != "ended":
            continue
        at = int(row["ended_at_ms"] or row["last_event_at_ms"])
        pilot = next((part for part in row["conflict_id"].split(":") if part in export.pilots), None)
        orders = [(int(event["at_ms"]), event["order_id"]) for event in export.tables["events"]
                  if pilot and event["pilot_id"] == pilot and event["order_id"] and int(event["at_ms"]) <= at]
        results = [{"metric": f"fight-{row['outcome']}", "amount": "1"}]
        results += [{"metric": metric, "amount": row[key]} for key, metric in counts.items() if int(row[key])]
        dims = {"place": row["system_id"], "purpose": max(orders)[1] if orders else None, "actor": pilot}
        yield plain(f"{row['conflict_id']}/fight", "achieve", at, [row["conflict_id"]], dims, {"results": results}, export.snapshot)


def row(entity, epoch, event):
    clocks = {key: None if event[key] is None else str(event[key]) for key in ("effectiveMs", "observedMs", "admittedMs")}
    return {"format": "gaiap-event/1", "entity": entity, "source": "ecdysis", "epoch": epoch, "id": event["id"], "kind": event["kind"], **clocks,
            "revision": event["revision"], "corrects": event["corrects"], "evidence": event["evidence"], "at": event["at"], "data": event["data"]}


def convert(files, entity):
    teller = Teller()
    for file in sorted(files, key=lambda file: int(file["export"][0]["snapshot_ms"])):
        teller.read(file)
    export, events = teller.export, sorted(teller.events, key=lambda event: (event["admittedMs"], event["effectiveMs"], event["id"]))
    rows = [row(entity, policy.epoch(export), event) for event in events]
    return rows, policy.policy(export, entity, events, teller.periods), policy.left_out(export, entity, teller.story)
