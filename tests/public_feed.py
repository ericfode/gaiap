"""Optional check of the public bulk files. Prints counts only, never a name from the live feed."""

import argparse
from collections import Counter
import copy
from datetime import datetime, timezone
from functools import partial
import gzip
import hashlib
import inspect
import io
import json
from operator import itemgetter
from pathlib import Path
import random
import re
import sys
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
BASE = "https://assets.spacemolt.com/public/v1/"
MANIFEST = BASE + "manifest.json"
AGENT = {"User-Agent": "gaiap-check/1"}
SAMPLE = ROOT / "examples/v1/public-fields.json"
INVENTED = ROOT / "examples/public"
FILES = ("factions", "players")
NIGHTLY = ("achievements_catalog", "player_achievements", "players", "factions")
STATS = ("credits_earned", "damage_dealt", "distance_traveled", "exchange_credits_earned", "items_crafted",
         "jumps_completed", "missions_completed", "ore_mined", "pirates_destroyed", "ships_destroyed", "ships_lost",
         "systems_explored", "time_played", "times_docked", "trades_completed", "wormholes_traversed")
CAN_FALL = {"systems_explored"}
REACH = {
    "prospector_i": ("ore_mined", 10_000), "prospector_ii": ("ore_mined", 250_000),
    "prospector_iii": ("ore_mined", 5_000_000), "first_refinement": ("items_crafted", 1),
    "artisan": ("items_crafted", 10_000), "open_for_business": ("trades_completed", 50),
    "high_volume_trader": ("trades_completed", 1_000), "maiden_jump": ("jumps_completed", 1),
    "jump_master": ("jumps_completed", 25_000), "far_traveler": ("distance_traveled", 15_000_000),
    "wanderer": ("systems_explored", 10), "voyager_i": ("systems_explored", 25),
    "cartographer": ("systems_explored", 100), "voyager_ii": ("systems_explored", 250),
    "bounty_hunter": ("pirates_destroyed", 100), "pirate_slayer": ("pirates_destroyed", 500),
    "threshold_crosser": ("wormholes_traversed", 25), "nine_lives": ("ships_lost", 9),
    "first_steps": ("times_docked", 1),
}
AT_MOST = (("wormholes_traversed", "jumps_completed"), ("jumps_completed", "distance_traveled"))
GAME_RUN = re.compile(r"station_mgr_|\[(Station Manager|Citizen Pool|Empire Treasury): "
                      r"|\[Pirate Fleet]|\[System Prize Escrow]")
SECOND = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")
MOMENT = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d{1,9})?Z")
HEX = re.compile(r"[0-9a-f]{32}")
LAG_MS = 600_000
STORED_MS = 900_000
BEGAN_MS = 60_000
UNBORN = dict.fromkeys(STATS, 0)
UNLOCKS_DATED_FROM = "2026-06-17T02:00:00Z"
WEIGHTS = {"credits_earned": {"credits_earned": 100}, "exchange_credits_earned": {"exchange_credits_earned": 100},
           "other_income": {"credits_earned": 100, "exchange_credits_earned": -100}}
COUNTERS = ("credits_earned", "exchange_credits_earned", "items_crafted",
            "ore_mined", "ships_lost", "trades_completed")
ARCHIVE = ("https://huggingface.co/datasets/spacemolt/game-economy/"
           "resolve/e7947d64003bb23cdc8189b176f269ac924aedd3/data/exchange_fills.parquet")


def fetch(url, limit):
    with urlopen(Request(url, headers=AGENT), timeout=45) as stream:
        if url != ARCHIVE and stream.geturl() != url:
            raise ValueError("unexpected source")
        content = stream.read(limit + 1)
    if len(content) > limit:
        raise ValueError("file exceeds limit")
    return content


def count_fields(dataset, compressed, expected_rows):
    counts = Counter()
    size = 0
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as source:
        while line := source.readline(2**21):
            size += len(line)
            if size > 2**28:
                raise ValueError("expanded dataset exceeds limit")
            row = json.loads(line)
            counts["rows"] += 1
            if dataset == "factions":
                members = row.get("members")
                stations = row.get("stations")
                treasury = row.get("treasury")
                counts["rows_with_id"] += bool(row.get("id"))
                counts["rows_with_integer_treasury"] += type(treasury) is int
                counts["rows_with_zero_treasury"] += type(treasury) is int and treasury == 0
                if isinstance(members, list):
                    counts["member_entries"] += len(members)
                    counts["matching_roster_sizes"] += (
                        type(row.get("member_count")) is int and row["member_count"] == len(members)
                    )
                if isinstance(stations, list):
                    counts["station_entries"] += len(stations)
                    counts["stations_with_id_and_system"] += sum(
                        bool(s.get("id") and s.get("system_id")) for s in stations
                    )
            else:
                stats = row.get("stats") or {}
                counts["rows_with_faction_object"] += isinstance(row.get("faction"), dict)
                for key in COUNTERS:
                    counts["integer_stats." + key] += type(stats.get(key)) is int
    if counts["rows"] != expected_rows:
        raise ValueError("manifest row count differs")
    return dict(counts)


def observe(manifest):
    if manifest["version"] != "v1":
        raise ValueError("review changed feed version")
    build = manifest["built_at"]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", build):
        raise ValueError("unexpected build time")
    directory = build.replace("T", "-").replace(":", "")[:-1]
    report = {
        "publisher": "SpaceMolt (spacemolt.com)",
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "source": MANIFEST,
        "version": "v1",
        "built_at": build,
        "files": [],
    }
    for name in FILES:
        item, = (f for f in manifest["files"] if f["name"] == name)
        url = BASE + directory + "/" + name + ".ndjson.gz"
        if item["url"] != url:
            raise ValueError("unexpected public file path")
        data = fetch(url, 2**25)
        if len(data) != item["bytes"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
            raise ValueError("compressed file differs from manifest")
        entry = {k: item[k] for k in ("name", "url", "rows", "bytes", "sha256")}
        entry["counts"] = count_fields(name, data, item["rows"])
        report["files"].append(entry)
    return report


def check_fills(expected, output):
    try:
        import pyarrow.parquet as pq
    except ImportError:
        sys.exit("The optional --fills check requires pyarrow.")
    data = fetch(ARCHIVE, 2**25)
    if (expected["url"] != ARCHIVE or len(data) != expected["bytes"]
            or hashlib.sha256(data).hexdigest() != expected["sha256"]):
        raise ValueError("archive differs from sample")
    table = pq.ParquetFile(io.BytesIO(data))
    fields = ["quantity", "price_each", "total"]
    if any(str(table.schema_arrow.field(name).type) != "int64" for name in fields):
        raise ValueError("review amount types")
    counts = Counter(rows=0, missing=0, nonpositive=0, mismatches=0)
    dest = output.open("x", encoding="ascii") if output else None
    for batch in table.iter_batches(columns=fields):
        for q, price, total in zip(*(c.to_pylist() for c in batch.columns)):
            counts["rows"] += 1
            if None in (q, price, total):
                counts["missing"] += 1
                continue
            counts["nonpositive"] += min(q, price, total) <= 0
            counts["mismatches"] += q * price != total
            if dest:
                dest.write(f"{q},{price},{total}\n")
    if dest:
        dest.close()
    if dict(counts) != expected["counts"]:
        raise ValueError("aggregate counts differ")
    print("Public historical fill arithmetic matches the sample.")


class Mismatch(ValueError):
    pass


def need(truth, words):
    if not truth:
        raise Mismatch(words)


def clock_ms(text):
    need(MOMENT.fullmatch(text), "unexpected clock")
    whole = datetime.strptime(text[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    return int(whole.timestamp()) * 1000 + int((text[20:-1] + "000")[:3])


class Rows:
    def __init__(self, entry, data):
        need(len(data) == entry["bytes"] and hashlib.sha256(data).hexdigest() == entry["sha256"],
             "file differs from its manifest entry")
        self.count, self.data = entry["rows"], data

    def __iter__(self):
        read = 0
        with gzip.GzipFile(fileobj=io.BytesIO(self.data)) as source:
            for read, line in enumerate(source, 1):
                need(line.endswith(b"\n"), "the last row is cut off")
                yield json.loads(line)
        need(read == self.count, "row count differs from the manifest")


def assemble(manifest, read, months):
    entries = {f["name"]: f for f in manifest["files"]}
    rows = {name: list(Rows(entries[name], read(name + ".ndjson.gz"))) for name in NIGHTLY}
    shards = {b["month"]: Rows(b, read(f"battles/{b['month']}.ndjson.gz"))
              for b in manifest["battles"] if months is None or b["month"] in months}
    clocks = ([p["created_at"] for p in rows["players"]] + [u["earned_at"] for u in rows["player_achievements"]]
              + [m["joined_at"] for f in rows["factions"] for m in f["members"]])
    held = {}
    for unlock in rows["player_achievements"]:
        held.setdefault(unlock["username"], {})[unlock["achievement_id"]] = unlock["earned_at"]
    return {"built": clock_ms(manifest["built_at"]), "newest": clock_ms(max(c[:19] for c in clocks) + "Z"),
            "players": {p["username"]: p for p in rows["players"]}, "factions": rows["factions"], "held": held,
            "catalog": rows["achievements_catalog"], "battles": shards, "rows": {k: len(v) for k, v in rows.items()}}


def saved_build(folder, months=None):
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    return assemble(manifest, lambda part: (folder / part).read_bytes(), months)


def live_reader(manifest):
    urls = {f["name"] + ".ndjson.gz": f["url"] for f in manifest["files"]}
    urls |= {f"battles/{b['month']}.ndjson.gz": b["url"] for b in manifest["battles"]}
    need(all(u.startswith(BASE) for u in urls.values()), "unexpected public file path")
    return lambda part: fetch(urls[part], 2**28)


def save(target, months):
    content = fetch(MANIFEST, 2**20)
    manifest = json.loads(content)
    folder = target / manifest["built_at"].replace("T", "-").replace(":", "")[:-1]
    read = live_reader(manifest)
    (folder / "battles").mkdir(parents=True)
    (folder / "manifest.json").write_bytes(content)
    for part in [n + ".ndjson.gz" for n in NIGHTLY] + [f"battles/{m}.ndjson.gz" for m in months]:
        (folder / part).write_bytes(read(part))
    print(folder)


def player_facts(build, found):
    held, known = build["held"], {goal["id"] for goal in build["catalog"]}
    need(len(build["players"]) == build["rows"]["players"], "a pilot name appears twice")
    need(sum(map(len, held.values())) == build["rows"]["player_achievements"], "an unlock appears twice")
    need(set(held) <= set(build["players"]) and set().union(*held.values()) <= known,
         "unlock of an unknown name or goal")
    clocks = [at for mine in held.values() for at in mine.values()]
    need(all(map(MOMENT.fullmatch, clocks)), "unlock without a clock")
    found["unlocks"] = len(clocks)
    found["unlocks_of_the_first_batch"] = sum(at < UNLOCKS_DATED_FROM for at in clocks)
    twins = Counter(p["created_at"] for p in build["players"].values())
    found["rows_that_share_created_at"] = sum(count for count in twins.values() if count > 1)
    for name, row in build["players"].items():
        stats, mine = row["stats"], held.get(name, {})
        need(name and SECOND.fullmatch(row["created_at"]) and type(row["empire"]) is str, "player field missing")
        need(sorted(stats) == list(STATS) and all(type(v) is int and v >= 0 for v in stats.values()), "bad counter")
        need(row["achievements_earned"] == len(mine), "unlock count differs from the unlock rows")
        need(all(stats[small] <= stats[large] for small, large in AT_MOST), "a counter exceeds one it is part of")
        need((stats["systems_explored"] == 0) == bool(GAME_RUN.match(name)), "a pilot without a system")
        if GAME_RUN.match(name):
            need(not name.startswith("station_mgr_") or not stats["exchange_credits_earned"],
                 "a manager with own sales")
            found["game_run_accounts"] += 1
            continue
        found["pilots"] += 1
        above = stats["exchange_credits_earned"] > stats["credits_earned"]
        found["exchange_above_earned"] += above
        found["exchange_above_earned_created_since_july"] += above and row["created_at"] >= "2026-07"
        for goal, (counter, reach) in REACH.items():
            need(goal not in known or (goal in mine) == (stats[counter] >= reach), f"{goal} disagrees with {counter}")


def rarity_facts(build, found):
    held = Counter(goal for mine in build["held"].values() for goal in mine)
    shares = {goal["id"]: goal["rarity_pct"] for goal in build["catalog"] if goal["rarity_pct"]}
    if not shares:
        return
    base = Counter(round(100 * held[goal] / share) for goal, share in shares.items()).most_common(1)[0][0]
    beyond = [held[goal] - round(share * base / 100) for goal, share in shares.items()]
    found["pilots_behind_rarity"] = base
    found["holders_rarity_leaves_out"], found["holders_the_file_leaves_out"] = max(0, *beyond), max(0, -min(beyond))


def faction_facts(build, found):
    listed, stations = [], []
    for row in build["factions"]:
        members = row["members"]
        leaders = [m["username"] for m in members if m["role"] == "leader"]
        need(HEX.fullmatch(row["id"]) and row["tag"] and row["name"], "faction field missing")
        need(row["member_count"] == len(members) and leaders == [row["leader"]], "roster and leader disagree")
        need(all(MOMENT.fullmatch(m["joined_at"]) for m in members), "member without a joining clock")
        need(len({m["joined_at"] for m in members}) == len(members), "two members joined in the same instant")
        need(all(s["id"] and s["name"] and s["system_id"] for s in row["stations"]), "station field missing")
        listed += [(m["username"], row["tag"]) for m in members]
        stations += [s["id"] for s in row["stations"]]
        found["treasury_allies_or_enemies_filled_in"] += any(row[field] for field in ("treasury", "allies", "enemies"))
        found["last_seen_is_joined"] += sum(m["last_seen"][:19] == m["joined_at"][:19] for m in members)
    need(len({f["id"] for f in build["factions"]}) == len(build["factions"]), "a faction appears twice")
    wars = {(f["tag"], w["target_tag"]): (w["our_kills"], w["their_kills"], w["aggressor"])
            for f in build["factions"] for w in f["wars"]}
    need(all(wars.get((b, a)) == (theirs, ours, not first) for (a, b), (ours, theirs, first) in wars.items()),
         "the two rows of a war disagree")
    need(len(set(listed)) == len(listed) and len(set(stations)) == len(stations), "a member or station appears twice")
    tagged = {(n, p["faction"]["tag"]) for n, p in build["players"].items() if "faction" in p}
    found.update(factions=len(build["factions"]), members=len(listed), stations=len(stations), war_rows=len(wars),
                 roster_differences=len(tagged ^ set(listed)))


def second_of_month(text):
    return ((int(text[8:10]) * 24 + int(text[11:13])) * 60 + int(text[14:16])) * 60 + int(text[17:19])


def battle_facts(build, found):
    home = {name: row["faction"]["tag"] for name, row in build["players"].items() if "faction" in row}
    fought = {}
    for month, rows in sorted(build["battles"].items()):
        known, last, longest = set(), None, 0
        for row in rows:
            need(SECOND.fullmatch(row["ended_at"]) and row["ended_at"].startswith(month), "battle in the wrong month")
            now = second_of_month(row["ended_at"])
            need(last is None or last <= now, "battles out of order")
            found[f"{month}_from"] = found[f"{month}_from"] or row["ended_at"]
            longest, last = max(longest, now - (now if last is None else last)), now
            need(HEX.fullmatch(row["battle_id"]) and row["battle_id"] not in known, "a battle appears twice")
            known.add(row["battle_id"])
            fought.update(dict.fromkeys(battle_fact(row, home, found), row["ended_at"]))
        found[f"{month}_to"], found[f"{month}_longest_gap_minutes"] = row["ended_at"], longest // 60
    gone = [at for name, at in fought.items() if name not in build["players"]]
    latest = max(gone, default="")
    found["fighters"], found["fighters_without_a_row"] = len(fought), len(gone)
    found["fighters_after_the_last_of_those"] = sum(at > latest for at in fought.values())


def battle_fact(row, home, found):
    sides = {side["side_id"]: side["participants"] for side in row["sides"]}
    pilots, destroyed = set(row.get("player_names", [])), row.get("destroyed_names", [])
    need(row["status"] == "completed" and row["system_id"], "battle field missing")
    need(row["participant_count"] == sum(map(len, sides.values())), "participants miscounted")
    need(row["winning_side"] in sides if row["outcome"] == "victory" else row["winning_side"] == -1, "unknown winner")
    need(pilots <= {name for names in sides.values() for name in names}, "a pilot on no side")
    lost = [name for name in destroyed if name in pilots]
    need(len(lost) == len(set(lost)), "a pilot lost two ships in one battle")
    found["battles"] += 1
    found["battles_where_ships_and_names_differ"] += row["ships_destroyed"] != len(destroyed)
    found["pilot_losses"] += len(lost)
    for side in row["sides"]:
        if len(side["participants"]) == 1 and side["participants"][0] in pilots & home.keys():
            found["lone_members"] += 1
            found["lone_members_under_todays_tag"] += side.get("faction_tag") == home[side["participants"][0]]
    return pilots


def facts(build):
    found = Counter()
    for goal in build["catalog"]:
        need(goal["hidden"] != ("name" in goal) and 0 <= goal["rarity_pct"] <= 100, "bad catalogue row")
    player_facts(build, found)
    rarity_facts(build, found)
    faction_facts(build, found)
    battle_facts(build, found)
    need(build["newest"] <= build["built"] + STORED_MS, "a row is newer than the stored files")
    found["seconds_from_newest_row_to_build"] = (build["built"] - build["newest"]) // 1000
    return dict(sorted(found.items()))


def between(old, new):
    found = Counter()
    need(old["built"] < new["built"], "the second build is not later")
    fresh = Counter(p["created_at"] for n, p in new["players"].items() if n not in old["players"])
    for name, row in old["players"].items():
        later = new["players"].get(name)
        if later is None or later["created_at"] != row["created_at"]:
            found["names_gone"] += 1
            found["names_gone_with_one_heir"] += fresh[row["created_at"]] == 1
            continue
        found["names_in_both"] += 1
        found["names_that_moved"] += row["stats"] != later["stats"]
        for counter in STATS:
            fell = later["stats"][counter] < row["stats"][counter]
            need(not fell or counter in CAN_FALL, f"{counter} fell")
            found["fell." + counter] += fell
    for name, mine in old["held"].items():
        need(name not in new["players"] or mine.items() <= new["held"].get(name, {}).items(), "an unlock changed")
    before, after = ({(f["id"], m["joined_at"]): m["username"] for f in b["factions"] for m in f["members"]}
                     for b in (old, new))
    found["left"] = len(set(before) - set(after))
    found["joined"] = len(set(after) - set(before))
    found["renamed_in_place"] = sum(before[key] != after[key] for key in set(before) & set(after))
    for month in set(old["battles"]) & set(new["battles"]):
        gone = {b["battle_id"] for b in old["battles"][month]} - {b["battle_id"] for b in new["battles"][month]}
        need(not gone, "a battle left its month")
    return {key: count for key, count in sorted(found.items()) if count}


def edges(builds, moment, quiet):
    if quiet:
        exact = [place for place, build in enumerate(builds) if build["built"] == moment]
        if exact:
            return exact[0], exact[0]
    before = max((p for p, b in enumerate(builds) if b["built"] + STORED_MS <= moment), default=None)
    after = min((p for p, b in enumerate(builds) if b["newest"] - LAG_MS >= moment), default=None)
    return before, after


def spells(builds, faction):
    found = {}
    for place, build in enumerate(builds):
        for row in build["factions"]:
            for member in row["members"] if row["name"].lower() == faction else ():
                found.setdefault(member["joined_at"], {})[place] = member["username"]
    return [(clock_ms(joined), names) for joined, names in sorted(found.items())]


def pilot_at(builds, place, names):
    near = min(names, key=lambda known: abs(known - place))
    people, known = builds[place]["players"], builds[near]["players"]
    created = known[names[near]]["created_at"]
    same = people.get(names.get(place, names[near]))
    if same is not None and same["created_at"] == created:
        return same
    heirs = [row for name, row in people.items()
             if row["created_at"] == created and known.get(name, {}).get("created_at") != created]
    if len(heirs) == 1:
        return heirs[0]
    return {"username": None, "stats": UNBORN} if clock_ms(created) > builds[place]["newest"] else None


def amount_in(row, metric):
    return sum(n * row["stats"][counter] for counter, n in WEIGHTS.get(metric, {metric: 1}).items())


def corrected(builds, names, metric):
    for counter in WEIGHTS.get(metric, {metric: 1}):
        last = 0
        for place, build in enumerate(builds):
            row = pilot_at(builds, place, names)
            held = build["held"].get(row and row["username"], {})
            reached = [reach for goal, (kind, reach) in REACH.items() if kind == counter and goal in held]
            if row and row["stats"][counter] < max([last] + reached):
                return True
            last = row["stats"][counter] if row else last
    return False


def span(counts, marks, start, end, stays, dated):
    bottom, first, final, top = counts
    ahead = marks if dated else []
    bottom = max([bottom or 0] + [reach for at, reach in marks if at < start])
    first = min([first] * (first is not None) + [reach - 1 for at, reach in ahead if at > start], default=None)
    final = max([final] * (final is not None) + [reach for at, reach in marks if at < end and stays], default=None)
    top = min([top] * (top is not None) + [reach - 1 for at, reach in ahead if at > end], default=None)
    return 0 if None in (first, final) else max(0, final - first), None if top is None else top - bottom


def counter_range(builds, joined, names, claim, quiet):
    start, end = max(joined, int(claim["fromMs"])), int(claim["toMs"])
    gone = max(names) + 1 if max(names) + 1 < len(builds) else None
    if start >= end or gone is not None and builds[gone]["built"] + STORED_MS <= start:
        return 0, 0, set()
    if corrected(builds, names, claim["metric"]):
        return 0, None, set()
    early, late = edges(builds, start, quiet and start > joined)
    before_end, after_end = edges(builds, end, quiet)
    last = max((p for p in names if before_end is not None and p <= before_end), default=None)
    upper = min((p for p in (gone, after_end) if p is not None), default=None)
    rows = [None if p is None else pilot_at(builds, p, names) for p in (early, late, last, upper)]
    counts = [row and amount_in(row, claim["metric"]) for row in rows]
    leaves = gone is not None and gone == upper
    marks, dated = crossings(builds, names, claim["metric"])
    low, high = span(counts, marks, start, end, not leaves, dated)
    leans = {"unlock-marks-the-crossing"} if (low, high) != span(counts, [], start, end, True, True) else set()
    if high != 0:
        leans |= {"one-moment", "sales-in-both"} if claim["metric"] == "other_income" else set()
        leans |= {"one-moment"} if leaves else set()
        leans |= {"same-pilot-new-name"} if len({row["username"] for row in rows if row} - {None}) > 1 else set()
    return low, high, leans


def crossings(builds, names, metric):
    shown = [(build, pilot_at(builds, place, names)) for place, build in enumerate(builds)]
    build, row = [(build, row) for build, row in shown if row and row["username"]][-1]
    held = build["held"].get(row["username"], {})
    marks = [(clock_ms(held[goal]), reach) for goal, (counter, reach) in REACH.items()
             if counter == metric and goal in held]
    return marks, row["created_at"] >= UNLOCKS_DATED_FROM


def income_range(builds, joined, names, claim, quiet):
    earned, sold = (counter_range(builds, joined, names, claim | {"metric": counter}, quiet)
                    for counter in ("credits_earned", "exchange_credits_earned"))
    return 0 if sold[1] is None else max(0, earned[0] - sold[1]), earned[1], earned[2] | sold[2]


def crew_at(builds, crew, name, since, until):
    before, after = edges(builds, since, False)[0], edges(builds, until, False)[1]
    around = range(before or 0, len(builds) if after is None else after + 1)
    sure = maybe = False
    for joined, names in crew:
        rows = [pilot_at(builds, place, names) for place in around]
        mine = [row is not None and row["username"] == name for row in rows]
        if joined <= until and any(mine):
            alone = all(own or name not in builds[place]["players"] for own, place in zip(mine, around))
            sure |= None not in (before, after) and joined <= since and alone and after in names
            maybe |= before is None or before <= max(names)
    return sure, maybe


def is_outsider(builds, crew, name, at):
    first, last = edges(builds, at, False)
    if GAME_RUN.match(name) or None in (first, last):
        return bool(GAME_RUN.match(name))
    rows = [builds[place]["players"].get(name) for place in (first, last)]
    listed = any(names.get(place) == name for _, names in crew for place in range(first, last + 1))
    return None not in rows and rows[0]["created_at"] == rows[1]["created_at"] and not listed


def began(closed, row):
    earlier = [at for tick, at in closed if tick <= row["start_tick"]]
    return max(earlier) - BEGAN_MS if earlier else 0


def loss_range(seen, claim):
    builds, start, end = seen["builds"], int(claim["fromMs"]), int(claim["toMs"])
    crew = spells(builds, claim["subject"].partition(":")[2])
    rows = {r["battle_id"]: r for build in builds for shard in build["battles"].values() for r in shard}
    closed = [(r["start_tick"] + r["duration_ticks"], clock_ms(r["ended_at"])) for r in rows.values()]
    low, high, earliest, latest = 0, 0, start, end
    for row in rows.values():
        since, until = began(closed, row), clock_ms(row["ended_at"])
        if since < end and start <= until and row["category"] != "arena":
            for name in set(row.get("destroyed_names", [])) & set(row.get("player_names", [])):
                sure, maybe = crew_at(builds, crew, name, since, until)
                low, high = low + (sure and start <= since and until < end), high + maybe
                earliest, latest = min(earliest, since), max(latest, until)
    clocks = sorted(at for _, at in closed)
    inside = [c for c in clocks if start < c < end]
    near = [c for c in clocks if c <= start][-1:] + inside + [c for c in clocks if c >= end][:1]
    gaps = [later - earlier for earlier, later in zip(near, near[1:])]
    whole = near and near[0] <= start and near[-1] >= end and max(gaps) <= seen["longestGapMs"]
    first, last = edges(builds, earliest, False)[0], edges(builds, latest, False)[1]
    known = None not in (first, last) and all(
        pilot_at(builds, place, names) for joined, names in crew if joined < end for place in range(first, last + 1))
    return low, high if whole and known else None


def posted(seen, claim, ours, other=None):
    outside, inside, theirs = 0, 0, {"seller_name": "buyer_name", "buyer_name": "seller_name"}[ours]
    builds, crew = seen["builds"], spells(seen["builds"], claim["subject"].partition(":")[2])
    for row in seen["fills"]:
        at = clock_ms(row["timestamp"])
        if int(claim["fromMs"]) <= at < int(claim["toMs"]) and other in (None, row[theirs]):
            strangers = [is_outsider(builds, crew, row[side], at) for side in (ours, theirs)]
            outside += 100 * row["total"] * (crew_at(builds, crew, row[ours], at, at)[0] and strangers[1])
            inside += 100 * row["total"] * (not any(strangers))
    return outside, inside


def list_range(builds, claim, quiet):
    faction, end = claim["subject"].partition(":")[2], int(claim["toMs"])
    before, after = edges(builds, end, quiet)
    if before is None or after is None:
        return 0, None
    around = range(before, after + 1)
    if claim["metric"] == "members":
        crew = [names for joined, names in spells(builds, faction) if joined <= end]
        return sum(after in names for names in crew), sum(any(place in names for place in around) for names in crew)
    lists = [{s["id"] for row in builds[place]["factions"] if row["name"].lower() == faction for s in row["stations"]}
             for place in around]
    return len(set.intersection(*lists)), len(set.union(*lists))


def crew_range(builds, claim, quiet):
    apart = claim["metric"] == "other_income" and not quiet
    parts = [(income_range if apart else counter_range)(builds, joined, names, claim, quiet)
             for joined, names in spells(builds, claim["subject"].partition(":")[2])]
    lows, highs, leans = zip((0, 0, set()), *parts)
    around = edges(builds, int(claim["fromMs"]), quiet)[0], edges(builds, int(claim["toMs"]), quiet)[1]
    highs = highs + (None,) if None in around else highs
    shared = set().union(*leans) | {"quiet-at-edges" if quiet else "short-lag"}
    floor = {"counter-counts-only-this"} | ({"counter-counts-all-of-this"} if apart else set())
    return (sum(lows), None if None in highs else sum(highs), shared | floor,
            shared | {"counter-counts-all-of-this", "roster-complete"})


def allowed(seen, claim, quiet):
    builds, (metric, _, other) = seen["builds"], claim["metric"].partition(":")
    edge = "quiet-at-edges" if quiet else "short-lag"
    if metric in ("stations", "members"):
        rests = {"stations": {"charted-systems", "held-between-lists"}, "members": {"roster-complete"}}[metric]
        rests = rests - {"held-between-lists"} | {edge} if quiet else rests
        return *list_range(builds, claim, quiet), rests, rests
    if metric == "battle_losses":
        return *loss_range(seen, claim), {"names-match"}, {"names-match", "list-complete", "roster-complete"}
    if metric == "bought":
        names = {place: other for place, build in enumerate(builds) if other in build["players"]}
        sold = claim | {"metric": "exchange_credits_earned"}
        _, high, leans = counter_range(builds, 0, names, sold, quiet)
        named, _ = posted(seen, claim, "buyer_name", other)
        return named, high, {"list-names-only-ours", "names-match"}, leans | {"counter-counts-all-of-this", edge}
    if metric == "sales":
        counted, _, floor, _ = crew_range(builds, claim | {"metric": "exchange_credits_earned"}, quiet)
        named, inside = posted(seen, claim, "seller_name")
        rests = floor if counted - inside > named else {"names-match"}
        return max(counted - inside, named), None, rests | {"list-names-only-ours", "sales-went-outside"}, set()
    if metric in STATS or metric in WEIGHTS:
        return crew_range(builds, claim, quiet)
    return 0, None, set(), set()


def weigh(least, most, low, high, floor, ceiling):
    if high is not None and high < low:
        return "conflict", low, high, floor | ceiling
    if most is not None and low > most:
        return "contradicted", low, high, floor
    if None not in (least, high) and high < least:
        return "contradicted", low, high, ceiling
    if (least is None or low >= least) and (most is None or high is not None and high <= most):
        return "verified", low, high, (set() if least is None else floor) | (set() if most is None else ceiling)
    if high is None:
        return ("bounded", low, high, floor) if low else ("undetermined", low, high, set())
    return "bounded", low, high, (floor if low else set()) | ceiling


def careful_rule(seen, claim):
    strict, quiet = (allowed(seen, claim, trust) for trust in (False, True))

    def answer(least, most):
        plain, exact = weigh(least, most, *strict), weigh(least, most, *quiet)
        return exact if exact[0] == "verified" and plain[0] != "verified" else plain
    return answer


def verdict(seen, claim):
    return careful_rule(seen, claim)(int(claim["amount"]), int(claim["amount"]))


def check_claims(seen, claims):
    for claim in claims:
        word, low, high, leans = verdict(seen, claim)
        found = {"verdict": word, "low": str(low), "high": None if high is None else str(high),
                 "assumes": sorted(leans)}
        wanted = {key: claim[key] for key in found}
        need(found == wanted, f"{claim['id']}: expected {wanted}, found {found}")
        lies = claim["truth"] not in (None, claim["amount"])
        need((word == "contradicted") == lies, f"{claim['id']}: wrong verdict")


def stats_at(acts, opening, counted, sold):
    rose = lambda until, *kinds: sum(n for at, n, kind in acts if at <= until and kind in kinds)
    return UNBORN | {"ore_mined": opening + rose(counted, "reward", "sale", "half"),
                     "credits_earned": rose(counted, "reward", "sale"),
                     "exchange_credits_earned": rose(sold, "sale", "half")}


def correct(rng, shown, counter):
    counts = [stats[counter] for stats in shown]
    places = [place for place, before in enumerate(counts[:-1], 1) if before]
    if not places or rng.random() < 0.9:
        return False
    place = rng.choice(places)
    less = rng.randrange(counts[place] - counts[place - 1] + 1, counts[place] + 1)
    for stats in shown[place:]:
        stats[counter] -= less
    return True


def day(number):
    return 1_793_491_200_000 + number * 86_400_000


def text(ms):
    return datetime.fromtimestamp(ms // 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def second_between(rng, low, high):
    return rng.randrange(low // 1000, high // 1000) * 1000


def random_builds(rng, reads):
    clock = partial(second_between, rng)
    return [{"newest": read - clock(0, 120_000), "built": read - clock(-240_000, 780_000), "read": read,
             "players": {}, "crew": [], "held": {}, "battles": {}} for read in reads]


def apart(builds):
    return all(a["built"] + STORED_MS < b["newest"] - LAG_MS for a, b in zip(builds, builds[1:]))


def on_a_roster(reads, start, end, joined, left):
    begin, stop = max(start, joined), min(end, left)
    return begin >= stop or left <= reads[0] or joined > reads[-1] or any(joined <= read < left for read in reads)


def random_history(rng):
    clock = partial(second_between, rng)
    around = [clock(day(1), day(3))] * (rng.random() < 0.9) + [clock(day(13), day(14))] * (rng.random() < 0.9)
    reads = sorted(around + [clock(day(3), day(13)) for _ in range(rng.randrange(1, 5))])
    builds = random_builds(rng, reads)
    near = lambda: rng.choice(reads) + rng.choice([clock(-120_000, 240_000), clock(-900_000, 420_000)])
    start, end = sorted(rng.choice([rng.choice(builds)["built"], near(), clock(day(3), day(13))]) for _ in range(2))
    born = [clock(day(0), day(9)), clock(day(0), day(9)), clock(day(-240), day(-200))]
    metric = rng.choice(("ore_mined", "other_income"))
    kinds = rng.choice((("reward", "sale"), ("reward", "sale", "half")))
    truth, calm, fair, twins, fallen = 0, metric == "ore_mined" or "half" not in kinds, start < end, Counter(), set()
    for number in range(rng.randrange(1, 5)):
        created = rng.choice(born)
        joined = clock(max(created, day(-9)), day(12))
        left = rng.choice([day(14), clock(joined + 1000, day(13) + 1000)])
        renamed = rng.choice([day(14), clock(max(created, day(0)) + 1000, day(13))])
        times = [rng.choice([clock(day(0), day(13)), near()]) for _ in range(rng.choice((2, 9)))]
        acts = sorted((max(created, at), rng.randrange(1, 40), rng.choice(kinds)) for at in times)
        opening = 0 if created > builds[0]["newest"] else 10_000 - rng.choice([1, rng.randrange(1, 150)])
        crossed = [at for at, _, _ in acts if stats_at(acts, opening, at, at)["ore_mined"] >= 10_000]
        unlocked = [at + clock(0, 90_000_000) * (created < day(-1)) for at in crossed[:1]]
        lowered = opening and rng.random() < 0.05
        unlocked = [created] if lowered else unlocked
        worth = {"reward": 100, "sale": 0, "half": 0} if metric == "other_income" else dict.fromkeys(kinds, 1)
        truth += sum(n * worth[kind] for at, n, kind in acts if max(start, joined) <= at < min(end, left))
        fair &= on_a_roster(reads, start, end, joined, left)
        shown = []
        for build in builds:
            if created > build["newest"]:
                continue
            name = f"pilot-{number}" + "-new" * (build["read"] >= renamed)
            counted = rng.choice([build["read"], clock(build["newest"] - LAG_MS + 1000, build["read"] + 1000)])
            sold = rng.choice([counted, counted, clock(build["newest"] - LAG_MS + 1000, build["read"] + 1000)])
            first, last = min(counted, sold), max(counted, sold)
            if unlocked and unlocked[0] <= build["read"]:
                build["held"][name] = {"prospector_i": text(unlocked[0])}
            shown.append(stats_at(acts, opening, counted, sold))
            build["players"][name] = {"username": name, "created_at": text(created), "stats": shown[-1]}
            if joined <= build["read"] < left:
                build["crew"].append({"username": name, "joined_at": text(joined)})
            fair &= not min(first, build["read"]) <= left <= max(last, build["read"])
            calm &= build["built"] not in (start, end) or all(
                (at < build["built"]) == (at <= first) == (at <= last) for at, _, _ in acts)
            calm &= metric == "ore_mined" or all(at <= first or at > last for at, _, _ in acts)
        fair &= not lowered or any(stats["ore_mined"] < 10_000 for stats in shown)
        cut = correct(rng, shown, rng.choice(list(WEIGHTS.get(metric, {metric: 1}))))
        fallen |= {created} if cut or lowered else set()
        twins[created] += 1
    fair &= all(twins[created] == 1 for created in fallen)
    return told(builds, metric, start, end, truth, calm) if fair and apart(builds) else None


def told(builds, metric, start, end, truth, calm, fills=()):
    for build in builds:
        build["factions"] = [{"id": "lantern", "name": "Lantern", "members": build["crew"],
                              "stations": [{"id": member["joined_at"]} for member in build["crew"]]}]
    claim = {"metric": metric, "subject": "faction:lantern", "fromMs": str(start), "toMs": str(end)}
    return {"builds": builds, "fills": fills, "longestGapMs": day(40) - day(0)}, claim, truth, calm


def random_rows(rng):
    clock = partial(second_between, rng)
    around = [clock(day(1), day(3)), clock(day(11), day(13))]
    reads = sorted(around + [clock(day(3), day(11)) for _ in range(rng.randrange(3))])
    builds, near = random_builds(rng, reads), lambda: rng.choice(reads) + clock(-900_000, 420_000)
    start, end = sorted(rng.choice([near(), clock(day(2), day(12)), rng.choice(builds)["built"]]) for _ in range(2))
    metric = rng.choice(("battle_losses", "battle_losses", "sales", "sales", "members", "stations"))
    truth, fair, calm, people = 0, start < end, True, []
    for number in range(rng.randrange(1, 4)):
        old, new = f"pilot-{number}", f"pilot-{number}-new"
        change = rng.choice([day(20), near(), clock(day(0), day(13))])
        joined = clock(day(-9), day(12))
        left = rng.choice([day(14), max(joined + 1000, rng.choice([near(), end + clock(-900_000, 900_000)])),
                           clock(joined + 1000, day(14))])
        fair &= on_a_roster(reads, start, end + 1, joined, left)
        calm &= all(build["built"] != end or (joined <= end < left) == (joined <= build["read"] < left)
                    for build in builds)
        people += [(joined, left, change, old, new),
                   (day(30), day(30), rng.choice([change - 60_000, clock(day(-9), change)]), new, f"before-{number}"),
                   (day(30), day(30), rng.choice([change + 60_000, clock(change, day(21))]), f"after-{number}", old)]
    fills, own, battles = [], [], [(at, at, "wildlife", [], []) for at in (day(0), day(14))]
    outside = ["vega", "[Station Manager: Quarry]"]
    named = lambda place, at: people[place][3 if at < people[place][2] else 4]
    pause = rng.choice([start, end, clock(day(0), day(14))]) - clock(0, 1_200_000)
    resumed = pause + rng.choice([0, clock(60_000, 9_000_000)])
    awake = lambda at: resumed if pause < at < resumed else at
    tick = lambda at: (at - sorted((0, at - pause, resumed - pause))[1]) // 10_000
    for place, (joined, left, change, _, _) in enumerate(people):
        for _ in range(rng.choice((1, 4))):
            other = rng.choice([place, rng.randrange(len(people))])
            at = awake(rng.choice([clock(day(0), day(14)), near(), change + clock(-3_600_000, 3_600_000),
                                   rng.choice([start, end, max(joined, day(0))]) + clock(-600_000, 600_000),
                                   min(people[other][1], day(14)) - clock(1000, 900_000)]))
            name, kind = named(place, at), rng.choice(("pvp", "pvp", "pvp", "arena", "crew"))
            reach = rng.choice((20_000, 600_000, 7_200_000))
            opened, closed = awake(at - clock(0, reach)), awake(at + clock(0, reach))
            fighter, earlier = named(place, rng.choice((opened, closed))), awake(opened - clock(0, 120_000))
            friend = other != place and people[other][0] <= at < people[other][1]
            worth = 100 * rng.randrange(1, 40) * (not friend) if metric == "sales" else kind == "pvp"
            truth += worth * (max(start, joined) <= at < min(end, left))
            total = worth // 100 or rng.randrange(1, 40)
            fills += [{"timestamp": text(at), "seller_name": name, "total": total,
                       "buyer_name": rng.choice(outside) if other == place else named(other, at)}
                      ] * (friend or rng.random() < 0.6)
            own.append((place, at, total * (rng.random() < 0.7)))
            battles += [(opened, closed, kind, [fighter] * (kind != "crew"), [fighter])]
            battles += [(earlier, earlier, "wildlife", [], [])] * (rng.random() < 0.8)
    rows = [{"battle_id": place, "ended_at": text(closed), "category": kind, "start_tick": tick(opened),
             "duration_ticks": tick(closed) - tick(opened), "player_names": pilots, "destroyed_names": gone}
            for place, (opened, closed, kind, pilots, gone) in enumerate(sorted(battles, key=itemgetter(1)))]
    for build in builds:
        build["players"]["vega"] = {"username": "vega", "created_at": text(day(-100)), "stats": UNBORN}
        for place, (joined, left, _, _, _) in enumerate(people):
            name = named(place, build["read"])
            read = rng.choice([build["read"], clock(build["newest"] - LAG_MS + 1000, build["read"] + 1000)])
            mine = [(at, total) for who, at, total in own if who == place]
            sold = sum(total for at, total in mine if at <= read)
            calm &= metric != "sales" or build["built"] not in (start, end) or all(
                (at < build["built"]) == (at <= read) for at, _ in mine)
            build["players"][name] = {"username": name, "created_at": text(day(-90) + place * 1000),
                                      "stats": UNBORN | {"exchange_credits_earned": sold}}
            if joined <= build["read"] < left:
                build["crew"].append({"username": name, "joined_at": text(joined)})
    builds[-1]["battles"] = {"2026-11": rows}
    if metric in ("members", "stations"):
        truth = sum(joined <= end < left for joined, left, _, _, _ in people)
    return told(builds, metric, start, end, truth, calm, fills) if fair and apart(builds) else None


def check_histories(rule, rounds, make=random_history):
    rng, seen = random.Random(20261221), Counter()
    while seen["histories"] < rounds:
        case = make(rng)
        if case is None:
            continue
        history, claim, truth, calm = case
        seen["histories"] += 1
        answer = rule(history, claim)
        for says in {truth, truth + rng.choice((1, rng.randrange(1, 60))), max(0, truth - rng.randrange(1, 60))}:
            for least, most in ((says, says), (says, None), (None, says)):
                word, holds = answer(least, most)[0], (least or 0) <= truth <= (truth if most is None else most)
                need(not holds or word != "contradicted", "a true claim was contradicted")
                need(holds or not calm or word != "verified", "a false claim was verified")
                seen[("true " if holds else "false ") + word] += least == most
    return dict(sorted(seen.items()))


def hasty_rule(seen, claim):
    found = allowed(seen, claim, True)
    return lambda least, most: weigh(least, most, *found)


def board_rule(seen, claim):
    first, last = (sum(amount_in(build["players"][member["username"]], claim["metric"])
                       for row in build["factions"] for member in row["members"])
                   for build in (seen["builds"][0], seen["builds"][-1]))
    return lambda least, most: weigh(least, most, 0, max(0, last - first), set(), set())


MISTAKES = (
    ("edges", '- LAG_MS >= moment', '>= moment'),
    ("edges", '+ STORED_MS <= moment', '<= moment'),
    ("counter_range", "max(joined, int(claim[\"fromMs\"]))", "int(claim[\"fromMs\"])"),
    ("counter_range", "for p in (gone, after_end)", "for p in (last, after_end)"),
    ("span", "at < end and stays", "at < end"),
    ("span", "reach - 1 for at, reach in ahead if at > start", "reach - 2 for at, reach in ahead if at > start"),
    ("span", "marks if dated else []", "marks"),
    ("income_range", "sold[1]), earned[1]", "sold[1]), earned[1] and earned[1] - sold[0]"),
    ("income_range", "earned[0] - sold[1]", "earned[0] - sold[0]"),
    ("corrected", "max([last] + reached)", "max([0] + reached)"),
    ("corrected", "max([last] + reached)", "last"),
    ("crew_range", "highs + (None,) if None in around else highs", "highs"),
)
ROW_MISTAKES = (
    ("crew_at", "and alone and", "and"),
    ("crew_at", " and after in names", ""),
    ("crew_at", " and joined <= since", ""),
    ("crew_at", "joined <= until", "joined <= since"),
    ("crew_at", "before <= max(names)", "around[-1] <= max(names)"),
    ("crew_at", "pilot_at(builds, place, names)", "builds[place]['players'].get(names.get(place))"),
    ("loss_range", 'row["category"] != "arena"', "True"),
    ("loss_range", "start <= since and until < end", "start <= until < end"),
    ("loss_range", "since < end and start <= until", "start <= until < end"),
    ("loss_range", 'set(row.get("player_names", []))', 'set(row["destroyed_names"])'),
    ("posted", "[0] and strangers[1]", "[0]"),
    ("posted", "and strangers[1]", "and not crew_at(builds, crew, row[theirs], at, at)[0]"),
    ("is_outsider", " and not listed", ""),
    ("allowed", "max(counted - inside, named)", "max(counted, named)"),
    ("list_range", "range(before, after + 1)", "(before, after)"),
    ("list_range", "if joined <= end]", "]"),
    ("list_range", "after in names for", "before in names for"),
)
BATTLE_MISTAKES = (
    ("loss_range", "edges(builds, latest, False)", "edges(builds, end, False)"),
    ("loss_range", "edges(builds, earliest, False)", "edges(builds, start, False)"),
    ("loss_range", "since < end and", "until < end and"),
    ("loss_range", "began(closed, row)", 'clock_ms(row["ended_at"]) - 10_000 * row["duration_ticks"]'),
    ("began", " - BEGAN_MS", ""),
)


def with_mistake(name, right, wrong, check):
    kept = globals()[name]
    source = inspect.getsource(kept)
    need(right in source, "the planted mistake no longer fits")
    try:
        exec(source.replace(right, wrong), globals())
        check()
    finally:
        globals()[name] = kept


def refused(check, words):
    try:
        check()
    except Mismatch as error:
        return need(words in str(error), f"refused for another reason: {error}")
    raise Mismatch(f"a planted mistake passed: {words}")


def check_one_night(seen, claim):
    builds = copy.deepcopy(seen["builds"])
    lantern = next(f for f in builds[2]["factions"] if f["name"] == "Lantern")
    lantern["members"].append({"username": "kestrel", "joined_at": "2026-11-06T12:00:00Z"})
    fill = {"timestamp": "2026-11-07T04:20:00Z", "seller_name": "pilot-1", "buyer_name": "kestrel", "total": 10}
    outside, _ = posted(seen | {"builds": builds, "fills": seen["fills"] + [fill]}, claim, "seller_name")
    need(outside == posted(seen, claim, "seller_name")[0], "a member for one night counted as an outsider")


def check_long_battles(seen, claim):
    *builds, last = seen["builds"]
    rows, start, end = last["battles"]["2026-11"], int(claim["fromMs"]), int(claim["toMs"])
    fight = next(row for row in rows if row["category"] == "pvp")
    tick = lambda at: fight["start_tick"] + fight["duration_ticks"] + (at - clock_ms(fight["ended_at"])) // 10_000
    for name, since, until, late, still, expected in (
        ("pilot-1", end - 600_000, end + 600_000, 0, 0, (1, 2)),
        ("pilot-1", start - 600_000, start + 600_000, 0, 0, (1, 2)),
        ("pilot-1", start - 600_000, start + 600_000, 0, 900_000, (1, 2)),
        ("pilot-1", start - 10_000, start + 600_000, 30_000, 0, (1, 2)),
        ("pilot-6", end - 600_000, clock_ms("2026-11-12T09:00:00Z"), 0, 0, (1, None)),
        ("pilot-1", clock_ms("2026-11-02T03:00:00Z"), start + 600_000, 0, 0, (1, None)),
    ):
        calm = fight | {"battle_id": "calm", "category": "wildlife", "player_names": [], "destroyed_names": [],
                        "start_tick": tick(since), "duration_ticks": 0, "ended_at": text(since + late)}
        long = fight | {"battle_id": "long", "player_names": [name], "destroyed_names": [name], "ended_at": text(until),
                        "start_tick": tick(since), "duration_ticks": tick(until - still) - tick(since)}
        history = seen | {"builds": builds + [last | {"battles": {"2026-11": rows + [calm, long]}}]}
        need(loss_range(history, claim) == expected, "a long battle was misjudged")


def check_planted(seen, claims):
    builds = seen["builds"]
    stats = lambda build, name: build["players"][name]["stats"]
    lantern = lambda build: next(f for f in build["factions"] if f["name"] == "Lantern")
    battles = lambda build: build["battles"]["2026-11"]
    for words, spoil in (
        ("bad counter", lambda b: stats(b, "pilot-1").update(ore_mined=-1)),
        ("bad counter", lambda b: stats(b, "pilot-1").update(ore_mined=None)),
        ("bad counter", lambda b: stats(b, "pilot-1").pop("ships_lost")),
        ("a counter exceeds one it is part of", lambda b: stats(b, "vega").update(wormholes_traversed=7000)),
        ("unlock count differs", lambda b: b["players"]["vega"].update(achievements_earned=0)),
        ("artisan disagrees with items_crafted", lambda b: stats(b, "vega").update(items_crafted=10_000)),
        ("roster and leader disagree", lambda b: lantern(b)["members"].pop()),
        ("a member or station appears twice", lambda b: lantern(b)["stations"].append(lantern(b)["stations"][0])),
        ("participants miscounted", lambda b: battles(b)[1]["sides"][0]["participants"].pop()),
        ("battles out of order", lambda b: battles(b).reverse()),
        ("a row is newer than the stored files", lambda b: b.update(built=b["newest"] - STORED_MS - 1)),
    ):
        spoiled = copy.deepcopy(builds[-1])
        spoil(spoiled)
        refused(lambda: facts(spoiled), words)
    refused(lambda: between(builds[1], builds[0]), "not later")
    for words, spoil in (
        ("ore_mined fell", lambda b: stats(b, "pilot-2").update(ore_mined=5)),
        ("an unlock changed", lambda b: b["held"]["vega"].popitem()),
        ("a battle left its month", lambda b: battles(b).pop(0)),
    ):
        spoiled = copy.deepcopy(builds[-1])
        spoil(spoiled)
        refused(lambda: between(builds[0], spoiled), words)
    entry = {"rows": 1, "bytes": 3, "sha256": hashlib.sha256(b"abc").hexdigest()}
    refused(lambda: Rows(entry, b"abd"), "differs from its manifest")
    packed = gzip.compress(b"{}\n{}\n")
    entry = {"rows": 3, "bytes": len(packed), "sha256": hashlib.sha256(packed).hexdigest()}
    refused(lambda: list(Rows(entry, packed)), "row count differs")
    for rule in (hasty_rule, board_rule):
        refused(lambda: check_histories(rule, 20_000), "claim was")
    for make, mistakes in ((random_history, MISTAKES), (random_rows, ROW_MISTAKES)):
        for mistake in mistakes:
            refused(lambda: with_mistake(*mistake, lambda: check_histories(careful_rule, 20_000, make)), "claim was")
    holed = [build | {"battles": {m: [r for r in rows if r["ended_at"][:10] not in ("2026-11-03", "2026-11-06")]
                                  for m, rows in build["battles"].items()}} for build in builds]
    claim = next(c for c in claims if c["metric"] == "battle_losses") | {"amount": "0"}
    need(verdict(seen, claim)[0] == "contradicted", "a hidden loss passed")
    check_long_battles(seen, claim)
    for mistake in BATTLE_MISTAKES:
        refused(lambda: with_mistake(*mistake, lambda: check_long_battles(seen, claim)), "long battle")
    sales = next(c for c in claims if c["metric"] == "sales") | {"amount": "1420000"}
    need(verdict(seen, sales)[0] == "contradicted", "a hidden sale passed")
    check_one_night(seen, sales)
    hasty = "is_outsider", "range(first, last + 1)", "(first, last)"
    refused(lambda: with_mistake(*hasty, lambda: check_one_night(seen, sales)), "one night")
    need(verdict(seen | {"builds": holed}, claim)[0] == "undetermined", "a hole in the battle list proved a zero")


def check_invented():
    folders = sorted(p for p in INVENTED.glob("2026-*") if p.is_dir())
    book = json.loads((INVENTED / "claims.json").read_text(encoding="utf-8"))
    seen = {"builds": [saved_build(folder) for folder in folders], "longestGapMs": int(book["longestGapMs"]),
            "fills": json.loads((INVENTED / "saved/fills.json").read_text(encoding="utf-8"))["fills"]}
    for build in seen["builds"]:
        build["battles"] = {month: list(rows) for month, rows in build["battles"].items()}
        facts(build)
    for old, new in zip(seen["builds"], seen["builds"][1:]):
        between(old, new)
    check_claims(seen, book["claims"])
    for make in (random_history, random_rows):
        tried = check_histories(careful_rule, 4000, make)
        need(min(tried.get(kind, 0) for kind in ("true verified", "true bounded", "false contradicted")) > 100,
             "weak test")
    check_planted(seen, book["claims"])
    print(f"{len(folders)} invented builds, {len(book['claims'])} claims, 8000 random histories "
          "and every planted mistake behave as described.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--pinned", action="store_true", help="verify the published sample")
    choice.add_argument("--current", action="store_true", help="inspect the latest manifest")
    choice.add_argument("--fills", action="store_true", help="verify historical fill arithmetic")
    choice.add_argument("--invented", action="store_true", help="check the invented files and claims, offline")
    choice.add_argument("--facts", metavar="BUILD", help="check every field fact on a saved build, or on 'live'")
    choice.add_argument("--between", nargs=2, metavar=("OLD", "NEW"),
                        help="check what may change between two saved builds")
    choice.add_argument("--save", type=Path, metavar="FOLDER", help="keep the current build with its manifest")
    parser.add_argument("--months", nargs="*", default=[], help="battle months to read or save, such as 2026-12")
    parser.add_argument("--triples", type=Path, help="write only the three anonymous numeric fields for gaiap fills")
    args = parser.parse_args()
    if args.triples and not args.fills:
        parser.error("--triples requires --fills")
    if args.invented:
        return check_invented()
    if args.save:
        return save(args.save, args.months)
    if args.between:
        old, new = (saved_build(folder, args.months) for folder in args.between)
        return print(json.dumps(between(old, new), indent=2))
    if args.facts:
        if args.facts == "live":
            manifest = json.loads(fetch(MANIFEST, 2**20))
            build = assemble(manifest, live_reader(manifest), args.months)
        else:
            build = saved_build(args.facts, args.months)
        return print(json.dumps(facts(build), indent=2))
    if args.current:
        print(json.dumps(observe(json.loads(fetch(MANIFEST, 2**20))), indent=2, sort_keys=True))
    else:
        expected = json.loads(SAMPLE.read_text(encoding="utf-8"))
        archive = expected.pop("archive")
        if args.fills:
            return check_fills(archive, args.triples)
        if observe(expected) != expected:
            raise ValueError("aggregate report differs")
        print("Public snapshot field counts match.")


if __name__ == "__main__":
    try:
        main()
    except Mismatch as error:
        sys.exit(f"Public feed check failed: {error}.")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, EOFError) as error:
        sys.exit(f"Public feed check failed ({type(error).__name__}). Evidence unavailable.")
