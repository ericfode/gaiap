"""Writes the policy that goes with the events, and the list of what stays out of the books."""
import collections

from export import NAME
from rows import about, need

AIMS = {"revenue": "earn", "production": "make", "investment": "build", "logistics": "move", "defense": "defend", "upkeep": "support"}
ENDS = {"ended": "ended_at_ms", "withdrawn": "withdrawn_at_ms"}
KINDS = {"wallet": "account", "treasury": "account", "prior-cash": "account", "hold": "ship", "tank": "ship", "fitted": "ship", "bay": "ship",
         "field": "ship", "locker": "storage", "bunker": "storage", "elsewhere": "unknown"}


def epoch(export):
    named = [row for row in export.tables["game_epochs"] if int(row["started_at_ms"]) <= export.start + 1]
    need(named, "no epoch covers the moment the books begin")
    return max(named, key=lambda row: int(row["started_at_ms"]))["epoch_id"]


def named(value):
    if isinstance(value, dict):
        yield from [value["place"]] if "place" in value else []
        value = list(value.values())
    for inner in value if isinstance(value, list) else []:
        yield from named(inner)


def station(place):
    head, _, rest = place.partition(":")
    return rest.split(":")[0] if head in ("locker", "bunker") else None if rest or head in KINDS else place


def places(events, export):
    held = {place for event in events for place in named(event["data"])}
    bases = {row["base_id"] for name in ("events", "postings", "market_books") for row in export.tables[name]} | {*map(station, held)}
    systems = {row["base_id"]: row["system_id"] for row in export.tables["events"] if row["base_id"] and row["system_id"]}
    found = held | bases | {event["at"].get("place") for event in events}
    found = (found | {systems.get(base) for base in found}) - {None}
    out = []
    for place in sorted(found):
        need(NAME.fullmatch(place), f"{place} is no public name. Replace names by aliases first")
        parent = systems.get(place) if station(place) == place else station(place)
        kind = KINDS.get(place.split(":")[0]) or ("station" if place in bases else "space")
        out.append({"id": place, "parent": parent, "kind": kind})
    return out


def purposes(export):
    made = collections.defaultdict(list)
    for row in sorted(export.tables["order_revisions"], key=lambda row: (row["order_id"], int(row["revision_num"]))):
        made[row["order_id"]].append(row)
    out = []
    known = {row["order_id"] for row in export.tables["orders"]}
    for row in sorted(export.tables["orders"], key=lambda row: row["order_id"]):
        parent = row["parent_order_id"] if row["parent_order_id"] in known else None
        out.append({"id": row["order_id"], "parent": parent, "title": row["title"] or row["order_id"],
                    "level": "standing" if row["kind"] == "upkeep" else "order", "aim": AIMS[row["kind"]], "goals": [],
                    "revisions": revisions(row, made[row["order_id"]])})
    return out


def revisions(order, made):
    draft, end = order["status"] == "draft", order.get(ENDS.get(order["status"]))
    steps = [(one["activated_at_ms"] or one["created_at_ms"], "paused" if draft else "active", one) for one in made if draft or one["status"] != "draft"]
    if end and made:
        steps.append((end, "closed", steps[-1][2] if steps else made[-1]))
    out = []
    for at, status, one in steps:
        if out and int(at) <= int(out[-1]["effectiveMs"]):
            at = out.pop()["effectiveMs"]
        out.append({"revision": len(out) + 1, "effectiveMs": at, "admittedMs": at, "status": status, "officer": one["created_by"],
                    "authority": one["order_revision_id"], "ceiling": order["budget_cr_scaled"]})
    return out


def levels(export, entity):
    ours = {"self", entity, *export.pilots}
    for row in export.tables["market_books"]:
        with about(f"market_books of {row['base_id']}"):
            yield from standings(row, ours)


def standings(row, ours):
    book = row["book_json"]
    earlier = {one["itemId"]: one["atMs"] for one in book.get("observedAtByItem") or []}
    for side, name in (("asks", "ask"), ("bids", "bid")):
        for one in book.get(side) or []:
            standing = ("ours" if ours & {one.get("ownerTag"), one.get("source")} else "cut-short" if one.get("truncated") else
                        "station" if one.get("source") == "station" else "named" if one.get("ownerTag") else "unnamed")
            yield standing, {"item": one["itemId"], "place": row["base_id"], "side": name, "price": str(one["priceCenti"]), "depth": str(one["qty"]),
                             "atMs": str(earlier.get(one["itemId"], row["observed_at_ms"]))}


def quotes(export, entity):
    def order(one):
        return one["place"], one["item"], one["side"], int(one["atMs"]), int(one["price"]), int(one["depth"])
    return sorted((one for standing, one in levels(export, entity) if standing not in ("ours", "cut-short")), key=order)


def parties(export, events):
    dealt = {event["at"]["party"] for event in events if event["at"].get("party") not in (None, event["at"].get("actor"))}
    members = {pilot: "related" if pilot in dealt else "member" for pilot in sorted({*export.pilots.values()})}
    return [{"id": name, "kind": kind} for name, kind in {**export.register.parties, **members}.items()]


def policy(export, entity, events, periods):
    prior, period = [None, *({key: str(value) for key, value in one.items()} for one in periods)][-2:]
    return {"format": "gaiap-policy/1", "entity": entity, "period": period, "prior": prior, "pools": "place", "materiality": "0",
            "purposes": purposes(export), "places": places(events, export), "parties": parties(export, events), "uses": [],
            "quotes": quotes(export, entity), "baseline": None, "public": None}


def left_out(export, entity, story):
    rent = collections.OrderedDict()
    for row in export.tables["rollup_base_hourly"]:
        sums = rent.setdefault(row["base_id"], collections.Counter())
        sums["rent"] += int(row["rent_centi"])
        sums["guests"] += int(row["tourism_delta_centi"])
    hours = export.tables["rollup_revision_pilot_hourly"]
    spent = {key: sum(int(row[key]) for row in hours) for key in ("tokens_total", "direct_cash_usd_micro", "direct_shadow_usd_micro")}
    ahead = collections.Counter(story.ahead)
    ahead.update(story.veiled)
    seen = [{"place": key[1], "lot": key[2], "unit": unit, "amount": str(amount)} for (key, unit), amount in sorted(ahead.items(), key=str) if amount]
    standings = collections.Counter(standing for standing, _ in levels(export, entity))
    held = [{"account": row["account_id"], "reserved": row["reserved_out_scaled"], "floor": row["survival_floor_scaled"]}
            for row in export.tables["accounts"] if int(row["reserved_out_scaled"]) or int(row["survival_floor_scaled"])]
    return {
        "format": "gaiap-ecdysis-left-out/1",
        "estimates": [{"account": account, "amount": str(amount)} for account, amount in sorted(story.marks.items()) if amount],
        "stations": [{"place": base, "rent": str(sums["rent"]), "guests": str(sums["guests"])} for base, sums in rent.items()],
        "rent_owed": [{"place": base, "amount": amount, "atMs": str(at)} for base, (at, amount) in sorted(export.owed.items())],
        "not_recorded": sorted(key for key, total in spent.items() if hours and not total),
        "booked_before_seen": seen,
        "held_back": held,
        "renamed": [{"unit": unit, "from": old, "to": new, "amount": str(amount)} for (unit, old, new), amount in sorted(story.renamed.items())],
        "price_levels": [{"standing": standing, "levels": str(count)} for standing, count in sorted(standings.items())],
        "on_trips": story.trips.waiting(),
        "unfinished_jobs": [{"lot": id, "cash": str(job.holds["cr"]), "goods": {unit: str(amount) for unit, amount in sorted(job.holds.items()) if unit != "cr"}}
                            for id, job in story.jobs.items()],
        "versions": [row["epoch_id"] for row in export.tables["game_epochs"]],
        "books_begin_ms": str(export.begin),
        "notes": [{"note": note, "times": str(times)} for note, times in sorted(story.notes.items())]}
