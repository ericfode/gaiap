"""Write the standard's event finder and its worked examples as events that run, with the balances they must give."""

import json
from pathlib import Path

from finder import FINDER
from cases import CASES, MINIMUM

HERE = Path(__file__).resolve().parent
TICK = 10_000
MEMBERS = ["pilot-1", "pilot-2", "pilot-3", "pilot-4"]
PLACES = {"aurora": "station", "borealis": "station", "foundry": "station", "quarry": "station", "treasury": "account"}
PARTIES = {"lantern": "self", "pilot-5": "related", "pilot-6": "related", "kestrel": "independent", "vega": "independent", "bank": "independent",
           "reserve": "autonomous", "insurer": "autonomous", "yard": "autonomous", "empire": "authority", "guests": "unknown"}
PRICES = [("crystal", "bid", 10_00, 10, "aurora"), ("pearl", "bid", 10_00, 4, "aurora"), ("lamp", "bid", 8_00, 100, "borealis"), ("plate", "bid", 7_50, 100, "foundry"),
          ("scrap", "bid", 2_00, 100, "foundry"), ("silver-ore", "bid", 6_00, 100, "aurora"), ("wreck", "bid", 50_00, 5, "aurora"), ("module", "bid", 50_00, 20, "aurora"),
          ("old-plate", "bid", 1_00, 10, "aurora"), ("amber", "bid", 10, 1000, "aurora"),
          ("amber", "ask", 9_00, 50, "aurora"), ("water", "ask", 10_00, 1000, "aurora"), ("tea", "ask", 20_00, 100, "aurora")]
PURPOSES = {"trade": "earn", "guest-water": "serve", "mining": "make", "refining": "make", "haul": "move", "fleet": "build", "search": "explore"}


def policy():
    spots = {**PLACES, **{f"{kind}:{pilot}": "ship" if kind == "hold" else "account" for pilot in MEMBERS for kind in ("hold", "wallet")}}
    return {
        "format": "gaiap-policy/1", "entity": "lantern", "period": {"fromMs": "0", "toMs": "864000000", "knownByMs": "950400000"}, "prior": None,
        "pools": "place", "materiality": "1000",
        "purposes": [{"id": name, "parent": None, "title": name.replace("-", " ").capitalize(), "level": "standing", "aim": aim, "goals": [], "revisions": []}
                     for name, aim in PURPOSES.items()],
        "places": [{"id": name, "parent": None, "kind": kind} for name, kind in spots.items()],
        "parties": [{"id": name, "kind": "member"} for name in MEMBERS] + [{"id": name, "kind": kind} for name, kind in PARTIES.items() if kind != "unknown"],
        "uses": [], "quotes": [{"item": item, "place": place, "side": side, "price": str(price), "depth": str(depth), "atMs": "0"} for item, side, price, depth, place in PRICES],
        "baseline": None, "public": None}


def written(rows, prefix):
    out, time, moments = [], 0, {}
    for number, row in enumerate(rows, 1):
        kind, data, at, own = (*row, {}, {})[:4]
        time = own.get("t", time + TICK)
        known, name = own.get("known", time), own.get("id", f"{prefix}{number}")
        moments[name] = moments[own["with"]] if "with" in own else time
        out.append({
            "format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind,
            "effectiveMs": None if own.get("timeless") else str(moments[name]), "observedMs": str(known), "admittedMs": str(known), "revision": own.get("revision", 1), "corrects": own.get("corrects"),
            "evidence": own.get("evidence", [] if own.get("asserted") else [f"receipt-{name}"]), "at": at, "data": data})
    return out


def lines(rows):
    return "".join(json.dumps(row) + "\n" for row in rows)


def found():
    rows, spans = [], []
    for row in FINDER:
        spans.append((len(rows), len(rows) + len(row["events"])))
        rows += row["events"]
    events = written(rows, "f")
    return events, [[event["id"] for event in events[a:b]] for a, b in spans]


def files():
    events, ids = found()
    out = {"policy.json": json.dumps(policy(), indent=1) + "\n", "finder.ndjson": lines(events)}
    for case in CASES:
        out[f"cases/{case['file']}.ndjson"] = lines(written(case["events"], "e"))
    said = lambda cells: {cell: str(amount) for cell, amount in sorted(cells.items())}
    out["expected.json"] = json.dumps({case["file"]: said(case["cells"]) for case in CASES}, indent=1) + "\n"
    out["earlier.json"] = json.dumps({case["file"]: {str(time): said(cells) for time, cells in case["then"].items()} for case in CASES if case["then"]}, indent=1) + "\n"
    out["README.md"] = readme(ids)
    return out


def readme(ids):
    text = [
        "# Every event of the standard, ready to run", "",
        "```sh", "gaiap book examples/book/cases/304-mining.ndjson examples/book/policy.json", "gaiap book examples/book/finder.ndjson examples/book/policy.json", "```", "",
        "```mermaid", "flowchart LR", '  M["make.py<br/>finder.py, cases.py"] --> E["events"] --> B{{"gaiap book"}} --> J["journal"]',
        '  M --> X["expected.json<br/>worked out by hand"]', '  J --> T{{"tests/book.py:<br/>the same?"}}', "  X --> T", "```", "",
        "| File | Holds |", "|---|---|",
        "| `cases/*.ndjson` | One small story for each worked example of the standard |",
        "| `expected.json` | The balances each story must end with, worked out by hand from the rule. Another program can test itself against them |",
        "| `earlier.json` | What some stories say about an earlier time, once all is known |",
        "| `finder.ndjson` | One event or a few for every row of the event finder, Annex A of the standard |",
        "| `policy.json` | Places, parties, purposes and prices of all of them |", "",
        "Run `python3 examples/book/make.py` after a change in `finder.py` or `cases.py`.", "",
        "## Worked examples", "", "| Rule | Story | The books then show | File |", "|---|---|---|---|"]
    for case in CASES:
        text.append(f"| {case['rule']} | {case['story']} | {case['shows']} | [{case['file']}](cases/{case['file']}.ndjson) |")
    text += ["", "## Minimum cases of section 804", "", "The first ten are the tests `MinimumCases` in [`tests/book.py`](../../tests/book.py). The others are files:", "", "| Case | File |", "|---:|---|"]
    text += [f"| {number} | {', '.join(f'[{file}](cases/{file}.ndjson)' for file in names)} |" for number, names in MINIMUM.items()]
    text += ["", "## Event finder", "", "Every row of Annex A, the events that say it, and the moves they give. Moves inside one account, registers and unpriced units are left out unless the row is about them."]
    section = None
    for row, names in zip(FINDER, ids):
        if row["section"] != section:
            section = row["section"]
            text += ["", f"### {section}", "", "| What happened | Say | Moves | Ids |", "|---|---|---|---|"]
        kinds = " + ".join(f"`{kind}`" for kind in dict.fromkeys(event[0] for event in row["events"])) or "nothing"
        moves = "<br/>".join(f"`{move}`" for move in row["moves"]) or "none"
        span = names[0] if len(names) == 1 else f"{names[0]} to {names[-1]}" if names else ""
        text.append(f"| {row['title']}{'. ' + row['note'] if row['note'] else ''} | {kinds} | {moves} | {span} |")
    return "\n".join(text) + "\n"


if __name__ == "__main__":
    (HERE / "cases").mkdir(exist_ok=True)
    for name, text in files().items():
        (HERE / name).write_text(text)
