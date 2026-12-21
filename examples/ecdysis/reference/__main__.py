"""Turns a gaiap-ecdysis/1 export into gaiap-event/1 events and a gaiap-policy/1 file, and lists what stays out."""
import collections
import json
import sys
from pathlib import Path

import policy
from export import Export, Refused, need, read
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


def row(entity, epoch, event):
    clocks = {key: None if event[key] is None else str(event[key]) for key in ("effectiveMs", "observedMs", "admittedMs")}
    return {"format": "gaiap-event/1", "entity": entity, "source": "ecdysis", "epoch": epoch, "id": event["id"], "kind": event["kind"], **clocks,
            "revision": event["revision"], "corrects": event["corrects"], "evidence": event["evidence"], "at": event["at"], "data": event["data"]}


def main(source, target, entity):
    export = Export(read(source))
    events, story = told(export)
    events += [*counted(export, story), *worked(export)]
    events.sort(key=lambda event: (event["admittedMs"], event["effectiveMs"], event["id"]))
    epoch = policy.epoch(export)
    out = Path(target)
    out.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(row(entity, epoch, event), separators=(",", ":")) for event in events]
    (out / "events.ndjson").write_text("\n".join(lines) + "\n")
    for name, value in (("policy", policy.policy(export, entity, events)), ("left-out", policy.left_out(export, story))):
        (out / f"{name}.json").write_text(json.dumps(value, indent=1) + "\n")
    print(f"{len(events)} events from {len(export.tables['postings'])} postings")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("usage: python3 examples/ecdysis/reference ROWS.ndjson OUT_DIR ENTITY")
    try:
        main(*sys.argv[1:])
    except Refused as why:
        sys.exit(f"refused: {why}")
