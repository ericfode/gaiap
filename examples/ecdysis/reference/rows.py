"""Reads gaiap-ecdysis/1 files, refuses one that lacks rows, and joins files that follow each other."""
import collections
import contextlib
import json
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
TABLES = json.loads((HERE / "columns.json").read_text())["tables"]


class Refused(Exception):
    pass


def need(holds, text):
    if not holds:
        raise Refused(text)


@contextlib.contextmanager
def about(id):
    try:
        yield
    except (LookupError, TypeError, ValueError, AttributeError, ArithmeticError) as why:
        raise Refused(f"{id}: its details have another shape than ecdysis writes: {why!r}") from why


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


def whole(tables):
    sums, counts, held = collections.Counter(), collections.Counter(), collections.Counter()
    for leg in tables["postings"]:
        key = leg["account_id"], leg["unit"], leg["basis"], leg["epoch_id"] or ""
        sums[key] += int(leg["delta_scaled"])
        counts[key] += 1
    for row in tables["balances"]:
        key = row["account_id"], row["unit"], row["basis"], row["epoch_key"]
        count = counts.pop(key, 0)
        need(count == int(row["within_count"]), f"{key[0]}: the file holds {count} of {row['within_count']} postings. They leave the database after seven days")
        need(sums[key] == int(row["within_scaled"]), f"{key[0]}: its postings in the file add up to {sums[key]}, and ecdysis says {row['within_scaled']}")
        held[key[:2]] += sum(int(row[part]) for part in ("opening_scaled", "before_scaled", "within_scaled", "after_scaled"))
    need(not counts, f"{min(counts, default=('',))[0]}: ecdysis has not counted these postings")
    for row in tables["accounts"]:
        amount = held.pop((row["account_id"], row["unit"]), 0)
        need(amount == int(row["evidenced_scaled"]), f"{row['account_id']}: its postings add up to {amount}, and ecdysis says {row['evidenced_scaled']}")
    need(not some(held), f"{min(some(held), default=('',))[0]}: it has postings, and it is not in the list of accounts")


def joined(old, new):
    tables = {**old, **new}
    for name, shape in TABLES.items():
        rows = {}
        for row in (*old[name], *new[name]) if "key" in shape else ():
            key = tuple(row[column] for column in shape["key"])
            need("fixed" not in shape or rows.get(key, row) == row, f"{name} {' '.join(key)} is not the same in two files")
            rows[key] = row
        if rows:
            tables[name] = list(rows.values())
    tables["balances"] = new["balances"]
    tables["postings"].sort(key=in_order)
    return tables


def in_order(leg):
    return int(leg["at_ms"]), leg["group_id"], leg["unit"], int(leg["line_no"])


def summed(balances, *parts):
    sums = collections.Counter()
    for row in balances:
        sums[row["account_id"], row["unit"]] += sum(int(row[part]) for part in parts)
    return sums


def some(sums):
    return {key: amount for key, amount in sorted(sums.items()) if amount}
