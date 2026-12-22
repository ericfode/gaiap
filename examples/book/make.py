"""Write each small story as events, with the balances worked out by hand."""

import json
from pathlib import Path

from cases import CASES

HERE = Path(__file__).resolve().parent
TICK = 10_000
MEMBERS = ["pilot-1", "pilot-2", "pilot-3"]
PLACES = {"foundry": "refinery", "aurora": "station", "borealis": "station", "quarry": "station", "treasury": "account"}
PARTIES = {"vega": "independent", "kestrel": "independent", "yard": "autonomous", "bank": "autonomous", "insurer": "autonomous", "empire": "authority"}
PURPOSES = {"plates": "earn", "bring-ore": "make", "smelt": "make", "sell-plates": "earn", "guest-water": "serve", "search": "explore", "fleet": "build"}


def policy():
    own = [(f"{kind}:{pilot}", pilot, what) for pilot in MEMBERS for kind, what in (("wallet", "account"), ("hold", "ship"))]
    return {
        "format": "gaiap-policy/1", "entity": "lantern", "period": {"fromMs": "0", "toMs": "2592000000", "knownByMs": "2592000000"}, "materiality": "1000",
        "purposes": [{"id": name, "parent": None, "title": name.replace("-", " ").capitalize(), "level": "standing", "aim": aim} for name, aim in PURPOSES.items()],
        "places": [{"id": name, "parent": None, "kind": kind} for name, kind in PLACES.items()] + [{"id": name, "parent": pilot, "kind": kind} for name, pilot, kind in own],
        "parties": [{"id": name, "kind": "member"} for name in MEMBERS] + [{"id": name, "kind": kind} for name, kind in PARTIES.items()]}


def written(rows):
    out, time, moments = [], 0, {}
    for number, row in enumerate(rows, 1):
        kind, data, at, own = (*row, {}, {})[:4]
        time = own.get("t", time + TICK)
        name, first = own.get("id", f"e{number}"), own.get("corrects")
        moments[name] = moments.get(first, time)
        known = str(own.get("known", time))
        out.append({"format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind, "effectiveMs": str(moments[name]), "observedMs": known,
                    "admittedMs": known, "revision": own.get("revision", 1), "corrects": first, "evidence": [f"receipt-{name}"], "at": at, "data": data})
    return out


def files():
    said = lambda cells: {cell: str(amount) for cell, amount in sorted(cells.items())}
    out = {f"cases/{case['file']}.ndjson": "".join(json.dumps(row) + "\n" for row in written(case["events"])) for case in CASES}
    expected = {case["file"]: {"end": said(case["cells"]), **({"then": {str(time): said(cells) for time, cells in case["then"].items()}} if case["then"] else {})} for case in CASES}
    return {**out, "policy.json": json.dumps(policy(), indent=1) + "\n", "expected.json": json.dumps(expected, indent=1) + "\n", "README.md": page()}


def page():
    rows = [f"| {case['rule']} | {case['story']} | {case['shows']} | [{case['file']}](cases/{case['file']}.ndjson) |" for case in CASES]
    return "\n".join([
        "# Small cases", "", "One story of a few events for each rule of the [standard](../../STANDARD.md) that surprises. The [event guide](../../docs/events.md) explains the events.", "",
        "```sh", "gaiap book examples/book/cases/304-mining.ndjson examples/book/policy.json", "```", "",
        "| Rule | Story | The books then show | File |", "|---|---|---|---|", *rows, "",
        "`expected.json` holds the balances at the end of each story, and `then` what the books said before a late receipt came. All of them were worked out by hand. Another program can test itself against them.", "",
        "In a balance, what you own and what you spent stands above zero, what you earned, owe and paid in below it. After a change in `cases.py` run `python3 examples/book/make.py`."]) + "\n"


if __name__ == "__main__":
    (HERE / "cases").mkdir(exist_ok=True)
    for old in (HERE / "cases").iterdir():
        old.unlink()
    for name, text in files().items():
        (HERE / name).write_text(text)
