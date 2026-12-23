"""Write two public builds around eight days of Lantern, as the game would: python3 examples/public/build.py [FOLDER]"""

import gzip
import hashlib
import json
from pathlib import Path
import sys

BUILT = ("2026-12-02T04:13:00Z", "2026-12-10T04:13:00Z")
COUNTERS = ("credits_earned", "exchange_credits_earned", "items_crafted", "missions_completed", "ore_mined", "ships_lost", "trades_completed", "time_played",
            "damage_dealt", "distance_traveled", "jumps_completed", "pirates_destroyed", "ships_destroyed", "systems_explored", "times_docked", "wormholes_traversed")
PILOTS = (
    ("kestrel", "2026-08-15T03:44:27Z", None, None, (104350, 60050, 0, 96, 0, 2, 61, 820060, 80, 1120991, 2077, 0, 0, 166, 722, 0), (1510, 1510, 0, 0, 0, 0, 1)),
    ("pilot-1", "2026-08-30T08:12:44Z", "LANT", "LANT", (12600, 11000, 35, 12, 200, 1, 18, 441140, 1210, 202114, 404, 1, 0, 31, 241, 0), (0, 0, 0, 0, 0, 0, 0, 230400)),
    ("pilot-2", "2026-08-31T10:02:09Z", "LANT", "LANT", (9500, 9100, 0, 3, 6400, 0, 17, 369000, 0, 52420, 105, 0, 0, 9, 214, 0), (0, 0, 0, 0, 800, 0, 0, 230400, 0, 16000, 32)),
    ("pilot-3", "2026-09-04T19:41:30Z", "LANT", "LANT", (2400, 2100, 4140, 1, 20, 0, 12, 330980, 0, 30115, 61, 0, 0, 7, 96, 0), (0, 0, 20, 0, 0, 0, 0, 230400)),
    ("pilot-4", "2026-09-20T06:15:00Z", "LANT", "LANT", (15200, 12700, 60, 4, 300, 1, 20, 276460, 900, 145230, 296, 1, 0, 12, 179, 0), (1200, 1200, 0, 0, 0, 1, 5, 219600, 90, 68000, 136)),
    ("pilot-5", "2026-09-29T14:23:51Z", "LANT", "LANT", (11980, 8080, 0, 14, 0, 1, 32, 317700, 320, 222554, 435, 0, 0, 48, 307, 0), (375, 240, 0, 2, 0, 0, 6, 216000, 0, 68000, 136)),
    ("pilot-6", "2026-11-18T17:05:02Z", None, "LANT", (300, 120, 0, 1, 40, 0, 2, 41200, 0, 9120, 18, 0, 0, 5, 14, 0), (0, 0, 0, 0, 0, 0, 0, 108000, 0, 4000, 8)),
    ("vega", "2026-08-12T00:30:12Z", "VEGA", "VEGA", (804700, 720200, 410, 31, 15, 5, 1205, 903380, 90210, 911987, 1820, 12, 7, 204, 880, 3), (960, 960, 0, 0, 0, 0, 1)),
)


def players(at):
    for name, created, *factions, before, rise in PILOTS:
        counts = [count + at * more for count, more in zip(before, rise + (0,) * (len(before) - len(rise)))]
        faction = {"faction": {"tag": factions[at], "name": factions[at].title(), "role": "member"}} if factions[at] else {}
        yield {"username": name, "created_at": created, **faction, "stats": dict(zip(COUNTERS, counts))}


def write(folder):
    for at, built in enumerate(BUILT):
        name = built[:-1].replace("T", "-").replace(":", "")
        rows = list(players(at))
        packed = gzip.compress("".join(json.dumps(row) + "\n" for row in rows).encode(), mtime=0)
        told = {"name": "players", "url": f"https://feed.example/public/v1/{name}/players.ndjson.gz", "rows": len(rows), "bytes": len(packed), "sha256": hashlib.sha256(packed).hexdigest()}
        (folder / name).mkdir(parents=True, exist_ok=True)
        (folder / name / "players.ndjson.gz").write_bytes(packed)
        (folder / name / "manifest.json").write_text(json.dumps({"version": "v1", "built_at": built, "date": built[:10], "files": [told]}, indent=1) + "\n")


if __name__ == "__main__":
    write(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent)
