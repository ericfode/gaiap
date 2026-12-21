"""Optional check of public bulk files. Outputs aggregate field counts only."""

import argparse
from collections import Counter
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from urllib.request import urlopen


BASE = "https://assets.spacemolt.com/public/v1/"
MANIFEST = BASE + "manifest.json"
SAMPLE = Path(__file__).resolve().parents[1] / "examples/v1/public-fields.json"
FILES = ("factions", "players")
COUNTERS = ("credits_earned", "exchange_credits_earned", "items_crafted",
            "ore_mined", "ships_lost", "trades_completed")
ARCHIVE = ("https://huggingface.co/datasets/spacemolt/game-economy/"
           "resolve/e7947d64003bb23cdc8189b176f269ac924aedd3/data/exchange_fills.parquet")


def fetch(url, limit):
    with urlopen(url, timeout=45) as stream:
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--pinned", action="store_true", help="verify the published sample")
    choice.add_argument("--current", action="store_true", help="inspect the latest manifest")
    choice.add_argument("--fills", action="store_true", help="verify historical fill arithmetic")
    parser.add_argument("--triples", type=Path, help="write only the three anonymous numeric fields for gaiap fills")
    args = parser.parse_args()
    if args.triples and not args.fills:
        parser.error("--triples requires --fills")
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
    except (OSError, ValueError, KeyError, TypeError, AttributeError, EOFError) as error:
        sys.exit(f"Public feed check failed ({type(error).__name__}). Evidence unavailable.")
