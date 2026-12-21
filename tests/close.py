"""Check gaiap close: python3 tests/close.py [path/to/gaiap] [--seeds N] [--only NAME]"""

import json
import pathlib
import subprocess
import sys

import close_reference

ROOT = pathlib.Path(__file__).resolve().parent.parent
CASES = ROOT / "examples" / "close"
KEYS = {
    "position": ("line",), "performance": ("line",), "cash": ("activity", "line"), "equity": ("line",), "funds": ("fund", "place", "lot"),
    "resources": ("item", "place"), "custody": ("item", "place", "lot", "party"), "values": ("item",), "outcomes": ("purpose", "metric"),
    "purposes": ("id",), "places": ("id",), "parties": ("id",), "effort": ("line", "unit"), "instruments": ("unit",),
    "open": ("kind", "line", "lot", "party"), "ageing": ("kind", "line", "unit"), "counts": ("unit", "place", "lot", "kept"), "public": ("metric", "subject"),
    "verdicts": ("id",), "doubts": ("kind", "place", "item", "purpose", "party"), "hours": ("pilot",), "notes": ("kind", "side", "line", "subject"), "trial": ("account", "unit"),
    "checks": ("id",), "lines": ("section", "line"), "measures": ("measure",), "sold": ("item",), "stock": ("item",)}


def run(gaiap, *args):
    return subprocess.run([gaiap, *map(str, args)], capture_output=True, text=True, cwd=ROOT)


def close(gaiap, journal, policy, *args):
    done = run(gaiap, "close", journal, policy, *args)
    assert done.returncode == 0, f"{journal}: {done.stderr}"
    return json.loads(done.stdout)


def find(doc, path):
    section, *rest = path.split("/")
    here = doc.get(section)
    if section in KEYS and isinstance(here, list):
        wanted = rest.pop(0)
        parts = wanted.split("|")
        rows = [row for row in here if ["-" if row[k] is None else row[k] for k in KEYS[section]][:len(parts)] == parts]
        if not rows:
            return None
        assert len(rows) == 1, f"{path} names {len(rows)} rows"
        here = rows[0]
    for part in rest:
        here = here[int(part)] if isinstance(here, list) else here[part]
    return here


def hand_worked(gaiap):
    wrong = []
    sys.path.insert(0, str(CASES))
    import make
    for path, text in make.files().items():
        assert (CASES / path).read_text() == text, f"{path} is not what make.py writes"
    checked = 0
    for expect in sorted(CASES.glob("*/*expect.json")):
        told = json.loads(expect.read_text())
        doc = close(gaiap, expect.parent / told["journal"], expect.with_name(expect.name.replace("expect", "policy")))
        for path, value in told["values"].items():
            found = find(doc, path)
            checked += 1
            if found != value:
                wrong.append(f"{expect.relative_to(CASES)} {path}: by hand {value}, printed {found}")
    assert not wrong, "\n".join(wrong)
    return f"{checked} hand-worked numbers"


def second_close(journal, policy):
    c = close_reference.Close(journal, json.loads(policy))
    position = c.lines(("asset", "liability", "equity"), False) + [c.accumulated()]
    return {
        "rules": c.rules(journal, policy), "position": position, "performance": c.lines(("revenue", "expense"), True), "result": c.result(), "cash": c.cash(),
        "liquidity": c.liquidity(), "funds": c.funds(), "equity": c.equity(), "resources": c.resources(), "custody": c.custody(), "values": c.values(),
        "outcomes": [row for row, *_ in c.outcomes()], "purposes": c.cut("purpose"), "places": c.cut("place"), "parties": c.cut("party"),
        "effort": c.lines(("time", "operator"), True), "instruments": c.instruments(), "open": c.open(), "ageing": c.ageing(), "counts": c.counts(),
        "public": c.public(), "trial": c.trial()}


def differences(mine, theirs, path=""):
    if isinstance(mine, dict) and isinstance(theirs, dict):
        for key in sorted(set(mine) | set(theirs)):
            yield from differences(mine.get(key, "absent"), theirs.get(key, "absent"), f"{path}/{key}")
    elif isinstance(mine, list) and isinstance(theirs, list) and len(mine) == len(theirs):
        for i, (a, b) in enumerate(zip(mine, theirs)):
            yield from differences(a, b, f"{path}/{i}")
    elif mine != theirs:
        yield f"{path}: python {json.dumps(mine)[:300]}, gaiap {json.dumps(theirs)[:300]}"


def agrees_with_second_close(gaiap):
    checked = 0
    for expect in sorted(CASES.glob("*/*expect.json")):
        journal, policy = expect.parent / json.loads(expect.read_text())["journal"], expect.with_name(expect.name.replace("expect", "policy"))
        doc = close(gaiap, journal, policy, "--refs", "all")
        mine = second_close(journal.read_text(), policy.read_text())
        wrong = list(differences(mine, {k: doc[k] for k in mine}))
        assert not wrong, f"{expect.relative_to(CASES)}\n" + "\n".join(wrong[:12])
        checked += 1
    return f"{checked} statements equal in full"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    gaiap = str(pathlib.Path(args[0]).resolve()) if args else "gaiap"
    for check in (hand_worked, agrees_with_second_close):
        print(f"{check.__name__}: {check(gaiap)}")


if __name__ == "__main__":
    main()
