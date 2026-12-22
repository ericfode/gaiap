"""Hold docs/statement.md and the statement part of docs/formats.md against the program and the schema"""

import json
import pathlib
import re
from decimal import Decimal

import close_schema

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATEMENT, FORMATS = (ROOT / "docs" / name for name in ("statement.md", "formats.md"))
STORY = re.compile(r"\[[a-z-]+\]\(\.\./examples/close/([a-z-]+)\)")
OPTIONS = ("--refs", "--rows", "--at", "--prior", "--compare", "--check")


def prose(path):
    return re.sub(r"```mermaid\n.*?```", "", path.read_text(), flags=re.S)


def cells(line):
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def tables(text):
    story, rows = None, []
    for line in [*text.splitlines(), ""]:
        if line.startswith("|"):
            rows.append(cells(line))
        else:
            if rows:
                yield story, rows[0], rows[2:]
            rows = []
        found = STORY.findall(line)
        story = found[-1] if found else None if line.startswith("## ") else story


def number(text):
    return Decimal(text.replace("−", "-").replace("**", "").replace(",", ""))


def shown(part, whole):
    if isinstance(part, dict):
        return isinstance(whole, dict) and all(key in whole and shown(value, whole[key]) for key, value in part.items())
    if isinstance(part, list):
        rest = iter(whole if isinstance(whole, list) else ())
        return all(any(shown(row, other) for other in rest) for row in part)
    return part == whole


def named(text):
    out = set()
    for quoted in re.findall(r"`([^`\n]+)`|\"([^\"\n]+)\"|^#+ ([a-z]\S+)$", text, re.M):
        for name in filter(None, quoted):
            out |= {name, *re.split(r"[/|<>: ]+", name)}
    return out


def vocabulary(value):
    if isinstance(value, dict):
        yield from (word for word in (*value.get("enum", ()), value.get("const")) if isinstance(word, str))
        yield from value["properties"] if isinstance(value.get("properties"), dict) else ()
    for part in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
        yield from vocabulary(part)


def every_word_is_explained():
    words = set(vocabulary(close_schema.SCHEMA))
    missing = sorted(words - named(prose(STATEMENT) + prose(FORMATS)))
    assert not missing, f"no page explains {', '.join(missing)}"
    for option in OPTIONS:
        assert re.search(rf"^\| `{option}[ `]", prose(STATEMENT), re.M), f"no table explains {option}"
    return len(words)


def end(text):
    account, *more = text.split()
    return {"account": account, **dict(part.split("=") for part in more)}


def published_journal(sale):
    def entry(key, ms, kind, at, *moves):
        return {**sale, "id": key, "kind": kind, **{f"{clock}Ms": str(ms) for clock in ("effective", "observed", "admitted")}, "evidence": [f"proof-{key}"], "at": dict(part.split("=") for part in at.split()),
                "moves": [{"unit": unit, "amount": amount, "from": end(a), "to": end(b), "basis": "observed", "clears": None} for unit, amount, a, b in moves]}
    work = "place=aurora purpose=guest-water actor=pilot-3"
    return [entry("e1", 0, "open", "place=aurora", ("cr", "10000", "equity:opening", "asset:cash place=treasury"), ("cr", "10000", "equity:opening", "asset:stock item=water"), ("item:water", "10", "in:opening", "held:free")),
            sale, entry("e43", 1000, "work", work, ("ms", "3600000", "time:available", "time:work")), entry("e44", 1000, "achieve", work, ("metric:guests", "4", "outcome:measured", "outcome:achieved"))]


def the_published_page_is_real(program):
    blocks = [json.loads(text) for text in re.findall(r"```json\n(.*?)\n```", FORMATS.read_text(), re.S)]
    page = {block["format"]: block for block in blocks if "format" in block}
    journal = "".join(json.dumps(row) + "\n" for row in published_journal(page["gaiap-ledger/2"]))
    real = json.loads(program.close(program.save("published.ndjson", journal), program.save("published.json", page["gaiap-policy/1"])))
    for key, value in page["gaiap-statement/1"].items():
        assert shown(value, real[key]), f"docs/formats.md, {key}: the program prints {json.dumps(real[key])[:900]}"
    return len(page["gaiap-statement/1"])


def stories(program, find):
    checked, seen = 0, {}
    for name, head, rows in tables(STATEMENT.read_text()):
        for row in rows if head[1:2] == ["Where"] else ():
            path = re.fullmatch(r"`([a-z-]+(?:/[^`]+)?)`", row[1])
            assert path and name, f"docs/statement.md: {row} names no place in the statement of a story"
            folder, where = ROOT / "examples" / "close" / name, path[1].replace("\\|", "|")
            first, _, rest = where.partition("/")
            part = f"{first}." if (folder / f"{first}.policy.json").exists() else ""
            if (name, part) not in seen:
                books = json.loads((folder / f"{part}expect.json").read_text())["journal"] if part else "journal.ndjson"
                seen[name, part] = json.loads(program.close(folder / books, folder / f"{part}policy.json"))
            found, told = find(seen[name, part], rest if part else where), row[-1]
            found = json.dumps(found) if found is None or isinstance(found, bool) else found
            wanted = told.strip("`") if told.startswith("`") else str(int(number(told) * (100 if head[-1] == "cr" else 1)))
            assert found == wanted, f"docs/statement.md, {name}, {path[1]}: the page says {told}, the program {found}"
            checked += 1
    return checked


def habits(program):
    folder = ROOT / "examples" / "close" / "habits"
    lines = {row["line"]: row for row in json.loads(program.close(folder / "journal.ndjson", folder / "policy.json"))["performance"]}
    rows = next(rows for name, head, rows in tables(STATEMENT.read_text()) if name == "habits" and "Three weeks before" in head)
    for line, before, amount, answer in rows:
        row = lines[line.strip("`")]
        told = [str(int(number(part) * 100)) for part in (*before.split(","), amount)]
        assert told == [*row["before"], row["amount"]] and answer.startswith("yes" if row["repeats"] else "no"), f"{line}: the page says {before} and {amount}, {answer}"
    return len(rows)


def two_weeks(program):
    folder = ROOT / "examples" / "close" / "better-week"
    pair = [program.save(f"{week}.json", program.close(folder / "week-1.journal.ndjson", folder / f"{week}.policy.json")) for week in ("week-1", "week-2")]
    real = {row["measure"]: row for row in json.loads(program.close("--compare", *pair))["measures"]}
    head, rows = next((head, rows) for name, head, rows in tables(STATEMENT.read_text()) if name == "better-week" and "Measure" in head)
    for first, *parts in rows:
        name, old, new = re.fullmatch(r"`([a-z-]+)`: ([\d.]+) to ([\d.]+)", first).groups()
        told = {part.strip("`"): int(number(text) * 100) for part, text in zip(head[1:], parts) if text}
        found = {part["part"]: int(part["amount"]) for part in real[name]["parts"]}
        assert [int(real[name][end]) for end in ("from", "to", "change")] == [int(number(old) * 100), int(number(new) * 100), told.pop("Change")], first
        assert all(found[part] == amount for part, amount in told.items()) and not any(amount for part, amount in found.items() if part not in told), f"{first}: {found}"
    return len(rows)


def limits(program):
    folder = ROOT / "examples" / "close" / "small-gaps"
    rows = next(rows for name, head, rows in tables(STATEMENT.read_text()) if name == "small-gaps" and "Limit" in head)
    for (limit, gaps, status), part in zip(rows, ("one-percent", "at-the-limit"), strict=True):
        page = json.loads(program.close(folder / "one-percent.journal.ndjson", folder / f"{part}.policy.json"))
        found = [page["rules"]["materiality"], next(note["amount"] for note in page["notes"] if note["kind"] == "unidentified"), page["status"]]
        assert found == [str(int(number(limit) * 100)), str(int(number(gaps) * 100)), status.strip("`")], found
    return len(rows)


def anchors(path):
    return {re.sub(r"[^\w\- ]", "", re.sub(r"\[([^]]+)\]\([^)]*\)", r"\1", title).lower()).replace(" ", "-") for title in re.findall(r"^#+ (.+)$", path.read_text(), re.M)}


def links():
    checked = 0
    for page in (STATEMENT, ROOT / "examples" / "close" / "README.md"):
        for link in re.findall(r"\]\(([^)]+)\)", prose(page)):
            name, _, anchor = link.partition("#")
            target = (page.parent / name).resolve() if name else page
            assert target.exists(), f"{page.name} links {link}, which does not exist"
            assert not anchor or target.name == "STANDARD.md" or anchor in anchors(target), f"{page.name} links {link}, and {target.name} has no such heading"
            checked += 1
    return checked


def told_cases():
    page = (ROOT / "examples" / "close" / "README.md").read_text()
    names = {path.name for path in (ROOT / "examples" / "close").iterdir() if path.is_dir() and path.name != "__pycache__"}
    told = re.findall(r"^\| \[([a-z-]+)\]\(([a-z-]+)\) \|", page, re.M)
    assert all(name == folder for name, folder in told) and sorted(name for name, _ in told) == sorted(names), f"examples/close/README.md differs from its folders: {names ^ {name for name, _ in told}}"
    return len(names)


def pages(program, find):
    words = every_word_is_explained()
    parts = the_published_page_is_real(program)
    told = stories(program, find) + habits(program) + two_weeks(program) + limits(program)
    return f"{words} words of the schema are explained, {parts} parts of the published page are real, {told} rows of tables, {links()} links and {told_cases()} examples agree with their files"
