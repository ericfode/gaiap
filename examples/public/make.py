"""Build the invented public files from world.json and activity.ndjson, or check the committed ones."""

import argparse
import copy
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib


HERE = Path(__file__).resolve().parent
SPACED = (", ", ": ")
COMPACT = (",", ":")
FLIGHT = {"jumps": "jumps_completed", "distance": "distance_traveled", "seconds": "time_played",
          "docks": "times_docked", "systems": "systems_explored"}
MANAGER = "station_mgr_"
WEEK = 7 * 86_400
CREDITS = {"exchange_credits_earned"}


def clock(text):
    return int(datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())


def ident(name):
    return "0" * 8 + hashlib.sha256(f"gaiap example {name}".encode()).hexdigest()[:24]


def instant(at, name):
    fraction = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16) % 10**9
    return f"{at[:-1]}.{fraction:09d}Z"


def by_length(value):
    if isinstance(value, dict):
        return {k: by_length(value[k]) for k in sorted(value, key=lambda k: (len(k), k))}
    return [by_length(v) for v in value] if isinstance(value, list) else value


def lines(rows, separators):
    text = "".join(json.dumps(r, ensure_ascii=False, separators=separators) + "\n" for r in rows)
    return text.encode()


def pack(content):
    body = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
    deflated = body.compress(content) + body.flush()
    head = bytes.fromhex("1f8b0800000000000203")
    return head + deflated + struct.pack("<II", zlib.crc32(content), len(content) % 2**32)


def counted(event):
    kind, who = event["kind"], event.get("by")
    if kind == "mine":
        yield who, "ore_mined", event["units"]
    elif kind == "craft":
        yield who, "items_crafted", event["units"]
    elif kind == "mission":
        yield who, "missions_completed", 1
        yield who, "credits_earned", event["reward"]
    elif kind == "loss":
        yield who, "ships_lost", 1
    elif kind == "fly":
        for word, counter in FLIGHT.items():
            yield who, counter, event[word]
    elif kind == "fill":
        value, own = event["quantity"] * event["price"], event.get("for") != "faction"
        instant = event["buyer" if event["waiting"] == "sell" else "seller"]
        if own and "credits_earned" not in event.get("missing", []):
            yield event["seller"], "credits_earned", value
        if own and not event["seller"].startswith(MANAGER):
            yield event["seller"], "exchange_credits_earned", value
        if not instant.startswith(MANAGER):
            yield instant, "trades_completed", 1
    elif kind == "battle":
        for name in event["players"]:
            yield name, "damage_dealt", event["damage"].get(name, 0)
            if name in event["destroyed"]:
                yield name, "ships_lost", 1
        for name, counter in event.get("kills", {}).items():
            yield name, counter, 1


class Galaxy:
    def __init__(self, world):
        self.world = world
        self.pilots = {}
        for row in world["pilots"]:
            stats = dict(zip(world["counters"], row["opening"], strict=True))
            self.pilots[row["name"]] = dict(row, stats=stats)
        self.unlocks = [dict(row) for row in world["unlocked"]]
        self.factions = copy.deepcopy(world["factions"])
        self.battles = []

    def faction_of(self, name):
        for faction in self.factions:
            for member in faction["members"]:
                if member["name"] == name:
                    return faction, member
        return None, None

    def apply(self, event):
        for name, counter, amount in counted(event):
            stats = self.pilots[name]["stats"]
            for goal in self.world["catalog"]:
                if goal.get("counter") == counter and stats[counter] < goal["reach"] <= stats[counter] + amount:
                    at = instant(event["at"], name + goal["id"])
                    self.unlocks.append({"name": name, "id": goal["id"], "at": at})
            stats[counter] += amount
        getattr(self, "on_" + event["kind"], lambda _: None)(event)

    def on_join(self, event):
        faction = next(f for f in self.factions if f["key"] == event["faction"])
        joined = instant(event["at"], event["by"])
        faction["members"].append({"name": event["by"], "role": event["role"], "joined": joined})

    def on_leave(self, event):
        faction, member = self.faction_of(event["by"])
        faction["members"].remove(member)

    def on_found(self, event):
        faction = next(f for f in self.factions if f["key"] == event["faction"])
        faction["stations"].append({"name": event["station"], "place": event["place"]})

    def on_rename(self, event):
        old, new = event["by"], event["to"]
        self.pilots[new] = dict(self.pilots.pop(old), name=new)
        for row in self.unlocks:
            row["name"] = new if row["name"] == old else row["name"]
        _, member = self.faction_of(old)
        if member:
            member["name"] = new

    def on_battle(self, event):
        world, sides = self.world, []
        for number, side in enumerate(event["sides"], 1):
            row = {"side_id": number, "participants": sorted(side["names"])}
            if "faction" in side:
                faction = next(f for f in self.factions if f["key"] == side["faction"])
                row.update(faction_id=ident(faction["key"]), faction_tag=faction["tag"])
            sides.append(row)
        length = event["seconds"] // world["tickSeconds"]
        elapsed = clock(event["at"]) - clock(world["firstTickAt"])
        best = max(sorted(event["damage"]), key=event["damage"].get)
        row = by_length({
            "battle_id": ident(event["at"] + event["place"]), "sides": sides, "status": "completed",
            "outcome": "victory", "category": event["category"], "ended_at": event["at"],
            "system_id": event["place"], "start_tick": world["firstTick"] + elapsed // world["tickSeconds"] - length,
            "top_damage": {"damage": event["damage"][best], "username": best}, "has_station": False,
            "player_names": sorted(event["players"]), "total_damage": sum(event["damage"].values()),
            "winning_side": event["winner"], "duration_ticks": length,
            "destroyed_names": sorted(event["destroyed"]), "ships_destroyed": len(event["destroyed"]),
            "participant_count": sum(len(s["participants"]) for s in sides)})
        self.battles.append(row | {"system_name": world["systems"][event["place"]]})

    def player_rows(self, moment):
        for name in sorted(self.pilots):
            pilot = self.pilots[name]
            if clock(pilot["created"]) > moment:
                continue
            row = {"username": name, "empire": pilot["empire"], "created_at": pilot["created"],
                   "stats": pilot["stats"], "achievements_earned": sum(u["name"] == name for u in self.unlocks)}
            faction, member = self.faction_of(name)
            if faction:
                row["faction"] = {"tag": faction["tag"], "name": faction["name"], "role": member["role"]}
            for source, field in (("titles", "titles"), ("clan", "clan_tag"), ("status", "status_message")):
                if source in pilot:
                    row[field] = pilot[source]
            if "colors" in pilot:
                row["primary_color"], row["secondary_color"] = pilot["colors"]
            yield by_length(row)

    def faction_rows(self):
        for faction in sorted(self.factions, key=lambda f: f["tag"]):
            members = [{"role": m["role"], "username": m["name"], "joined_at": m["joined"], "last_seen": m["joined"]}
                       for m in sorted(faction["members"], key=lambda m: m["name"])]
            stations = [{"id": ident(s["name"]), "name": s["name"], "system_id": s["place"],
                         "system_name": self.world["systems"][s["place"]]} for s in faction["stations"]]
            row = {"id": ident(faction["key"]), "tag": faction["tag"], "name": faction["name"], "wars": [],
                   "allies": [], "enemies": [], "leader": faction["leader"], "founder": faction["founder"],
                   "members": members, "stations": sorted(stations, key=lambda s: s["id"]), "treasury": 0,
                   "created_at": faction["created"], "member_count": len(members),
                   "primary_color": faction["colors"][0], "secondary_color": faction["colors"][1]}
            if "description" in faction:
                row["description"] = faction["description"]
            yield by_length(row)

    def unlock_rows(self):
        for row in sorted(self.unlocks, key=lambda u: (u["name"], u["id"])):
            yield {"username": row["name"], "earned_at": row["at"], "achievement_id": row["id"]}

    def catalog_rows(self, moment):
        people = sum(clock(p["created"]) <= moment for p in self.pilots.values())
        for goal in self.world["catalog"]:
            holders = sum(u["id"] == goal["id"] for u in self.unlocks)
            row = {k: goal[k] for k in ("id", "name", "description", "category", "points") if k in goal}
            yield row | {"rarity_pct": holders * 100 / people, "hidden": goal["hidden"]}


def shown(name):
    return f"[Station Manager: {name.removeprefix(MANAGER).title()}]" if name.startswith(MANAGER) else name


def posted(world, events):
    until = clock(world["fillsSaved"])
    rows = [{"id": ident(e["at"] + e["seller"]), "timestamp": instant(e["at"], e["seller"])[:26] + "Z",
             "item_id": e["item"], "item_name": e["item"].replace("_", " ").title(),
             "station_id": ident(e["place"].title()), "station_name": e["place"].title(),
             "quantity": e["quantity"], "price_each": e["price"],
             "total": e["quantity"] * e["price"], "buyer_name": shown(e["buyer"]), "seller_name": shown(e["seller"]),
             "is_npc": False, "order_type": e["waiting"]}
            for e in reversed(events) if e["kind"] == "fill" and until - WEEK <= clock(e["at"]) <= until]
    return (json.dumps({"count": len(rows), "fills": rows}, indent=2) + "\n").encode()


def listed(name, url, key, content):
    packed = pack(content)
    return packed, {key: name, "url": url, "rows": content.count(b"\n"), "bytes": len(packed),
                    "sha256": hashlib.sha256(packed).hexdigest()}


def build_all(world, events):
    galaxy, files, waiting = Galaxy(world), {}, list(events)
    for build in world["builds"]:
        read = clock(build["counters"])
        while waiting and clock(waiting[0]["at"]) <= read:
            galaxy.apply(waiting.pop(0))
        folder = build["built"][:-1].replace("T", "-").replace(":", "")
        contents = [("achievements_catalog", lines(galaxy.catalog_rows(read), COMPACT)),
                    ("player_achievements", lines(galaxy.unlock_rows(), SPACED)),
                    ("players", lines(galaxy.player_rows(read), SPACED)),
                    ("factions", lines(galaxy.faction_rows(), COMPACT))]
        entries, shards = [], []
        for name, content in contents:
            url = f"{world['feed']}{folder}/{name}.ndjson.gz"
            packed, entry = listed(name, url, "name", content)
            files[f"{folder}/{name}.ndjson.gz"] = packed
            entries.append(entry)
        for month in sorted({b["ended_at"][:7] for b in galaxy.battles}):
            rows = [b for b in galaxy.battles if b["ended_at"][:7] == month]
            packed, entry = listed(month, f"{world['feed']}battles/{month}.ndjson.gz", "month", lines(rows, COMPACT))
            files[f"{folder}/battles/{month}.ndjson.gz"] = packed
            shards.append(entry)
        manifest = {"version": "v1", "built_at": build["built"], "date": build["built"][:10],
                    "files": entries, "battles": shards,
                    "format": "gzipped newline-delimited JSON (one object per line)",
                    "license": "Invented data for tests. Free to use.",
                    "contact": "https://feed.example/data", "notes": ["Nothing in these files is real."]}
        files[f"{folder}/manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    return files | {"saved/fills.json": posted(world, events)}


def true_amount(claim, world, events):
    start, end = int(claim["fromMs"]) // 1000, int(claim["toMs"]) // 1000
    galaxy, total = Galaxy(world), 0
    metric, _, other = claim["metric"].partition(":")
    ours = lambda name: (galaxy.faction_of(name)[0] or {}).get("key") == "lantern"
    for event in events:
        at = clock(event["at"])
        if at >= end:
            break
        value = 100 * event.get("quantity", 0) * event.get("price", 0)
        if at >= start:
            if metric == "sales" and event["kind"] == "fill":
                total += value * (ours(event["seller"]) and not ours(event["buyer"]))
            elif metric == "bought" and event["kind"] == "fill":
                total += value * (ours(event["buyer"]) and event["seller"] == other)
            elif metric == "battle_losses" and event["kind"] == "battle":
                total += sum(ours(name) for name in event["players"] if name in event["destroyed"])
            elif metric == "other_income":
                total += 100 * event.get("reward", 0) * ours(event.get("by"))
            else:
                total += sum(n * (100 if metric in CREDITS else 1)
                             for who, counter, n in counted(event) if counter == metric and ours(who))
        galaxy.apply(event)
    lantern = next(f for f in galaxy.factions if f["key"] == "lantern")
    return {"stations": len(lantern["stations"]), "members": len(lantern["members"])}.get(metric, total)


def check(files, folder):
    kept = {str(path.relative_to(folder)) for top in ("2026-*", "saved")
            for path in folder.glob(top + "/**/*") if path.is_file()}
    if kept != set(files):
        raise ValueError(f"file list differs: {sorted(kept ^ set(files))}")
    for name, content in files.items():
        saved = (folder / name).read_bytes()
        if name.endswith(".gz"):
            if gzip.decompress(saved) != gzip.decompress(content):
                raise ValueError(f"{name} differs from the activity log")
            continue
        if name.startswith("saved/"):
            if saved != content:
                raise ValueError(f"{name} differs from the activity log")
            continue
        entry_of = lambda text: {e["url"]: e for key in ("files", "battles") for e in json.loads(text)[key]}
        fresh, old = entry_of(content), entry_of(saved)
        for url, entry in old.items():
            part = url.split("/v1/")[1]
            path = Path(name).parent / part if part.startswith("battles/") else Path(part)
            data = (folder / path).read_bytes()
            seen = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            if entry != fresh[url] | seen:
                raise ValueError(f"{name} does not describe {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the committed files instead of writing them")
    args = parser.parse_args()
    world = json.loads((HERE / "world.json").read_text(encoding="utf-8"))
    events = [json.loads(line) for line in (HERE / "activity.ndjson").read_text(encoding="utf-8").splitlines()]
    if [e["at"] for e in events] != sorted(e["at"] for e in events):
        raise ValueError("activity.ndjson is not in time order")
    files = build_all(world, events)
    if args.check:
        check(files, HERE)
    else:
        for name, content in files.items():
            path = HERE / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    claims = json.loads((HERE / "claims.json").read_text(encoding="utf-8"))["claims"]
    for claim in claims:
        if claim["truth"] is not None and int(claim["truth"]) != true_amount(claim, world, events):
            raise ValueError(f"{claim['id']}: the log gives {true_amount(claim, world, events)}, not {claim['truth']}")
    print(f"{len(files)} files and {len(claims)} claims agree with the activity log.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"examples/public: {error}")
