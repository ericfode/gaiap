"""Tells the story again at every moment something new became known, and turns the differences into revisions."""
import collections

import policy
from export import Export, need
from story import HOUR, Story

FIELDS = ("kind", "effectiveMs", "observedMs", "evidence", "at", "data")


def told(export):
    chains, out, story = {}, [], None
    for now in [0, *export.times()]:
        story = Story(export, now)
        for id, event in story.events.items():
            old = chains.get(id)
            if old and all(old[field] == event[field] for field in FIELDS):
                continue
            need(not old or (old["kind"], old["effectiveMs"]) == (event["kind"], event["effectiveMs"]), f"{id} changed its kind")
            need(not old or old["kind"] != "void", f"{id} was taken back before")
            chains[id] = link(id, event, old, now)
            out.append(chains[id])
        for id, old in chains.items():
            if id not in story.events and old["kind"] != "void":
                chains[id] = link(id, {**old, "kind": "void", "data": {}, "known": now}, old, now)
                out.append(chains[id])
    return out, story


def link(id, event, old, now):
    admitted = max(event["known"], now, event["observedMs"] or 0, event["effectiveMs"], old["admittedMs"] if old else 0)
    revision = old["revision"] + 1 if old else 1
    name = id if not old else f"{id}/void" if event["kind"] == "void" else f"{id}/v{revision}"
    return {**event, "id": name, "admittedMs": admitted, "revision": revision, "corrects": old["id"] if old else None}


def plain(id, kind, at, evidence, dims, data, known=None):
    dims = {key: value for key, value in dims.items() if value is not None}
    return {"id": id, "kind": kind, "effectiveMs": at, "observedMs": at, "admittedMs": max(at, known or at), "revision": 1,
            "corrects": None, "evidence": evidence, "at": dims, "data": data}


def counted(export, story):
    inside = range(export.start + 1, min(export.end, export.snapshot) + 1)
    seen = collections.defaultdict(list)
    for id, event in export.events.items():
        seen[event["pilot_id"]].append((int(event["at_ms"]), export.received.get(id, export.snapshot)))
    for row in export.tables["pilot_checkpoints"]:
        at, pilot = int(row["updated_at_ms"]), row["pilot_id"]
        if at in inside:
            data = {"cash": [{"place": f"wallet:{pilot}", "amount": row["credits_centi"]}]}
            if row["fuel"] is not None:
                data["goods"] = [{"item": "fuel", "units": row["fuel"], "place": f"tank:{pilot}"}]
            known = max((received for when, received in seen[pilot] if when <= at), default=export.snapshot)
            yield plain(f"checkpoint:{pilot}", "count", at, [f"checkpoint:{pilot}"], {"actor": pilot}, data, known)
    for row in export.tables["storage_observation_latest"]:
        at, base, source = int(row["observed_at_ms"]), row["base_id"], row["source_fact_id"]
        place = {"lockbox": base, "bunker": f"bunker:{base}", "personal_storage": f"locker:{base}:{row['owner_id']}"}[row["custody"]]
        if at in inside:
            known = {unit[5:] for (where, unit), _ in story.free.items() if where == place and unit != "cr"}
            units = {**dict.fromkeys(known, "0"), **row["quantities_json"]}
            goods = [{"item": item, "units": str(units[item]), "place": place} for item in sorted(units)]
            if goods:
                yield plain(f"count:{place}", "count", at, [source], {}, {"goods": goods}, export.received.get(source, export.snapshot))


def worked(export):
    for row in export.tables["rollup_revision_pilot_hourly"]:
        start, order, pilot = int(row["bucket_start_ms"]), row["order_id"], row["pilot_id"]
        at, active = min(start + HOUR - 1, export.snapshot), int(row["active_socket_ms"])
        spans = (("work", active), ("offline", int(row["assigned_berth_ms"]) - active))
        data = {"time": [{"as": name, "amount": str(amount)} for name, amount in spans if amount > 0]}
        spent = [{"unit": unit, "amount": row[key]} for unit, key in (("tokens", "tokens_total"), ("micro_usd", "direct_cash_usd_micro")) if int(row[key])]
        if spent:
            data["spent"] = spent
        if any(data.values()):
            id = f"hour:{start}:{row['order_revision_id']}:{pilot}"
            yield plain(id, "work", at, [id], {"purpose": order, "actor": pilot}, data)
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


def convert(tables, entity):
    export = Export(tables)
    events, story = told(export)
    events += [*counted(export, story), *worked(export), *fought(export)]
    events.sort(key=lambda event: (event["admittedMs"], event["effectiveMs"], event["id"]))
    rows = [row(entity, policy.epoch(export), event) for event in events]
    return rows, policy.policy(export, entity, events), policy.left_out(export, entity, story)
