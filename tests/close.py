"""Check gaiap close: python3 tests/close.py [path/to/gaiap] [--seeds N] [--only NAME]"""

import json
import pathlib
import subprocess
import sys
import tempfile

import close_judgement

ROOT = pathlib.Path(__file__).resolve().parent.parent
CASES = ROOT / "examples" / "close"
KEYS = {
    "position": ("line",), "performance": ("line",), "cash": ("activity", "line"), "equity": ("line",), "funds": ("fund", "place", "lot"),
    "resources": ("item", "place"), "custody": ("item", "place", "lot", "party"), "values": ("item",), "outcomes": ("purpose", "metric"),
    "purposes": ("id",), "places": ("id",), "parties": ("id",), "effort": ("line", "unit"), "instruments": ("unit",),
    "open": ("kind", "line", "lot", "party"), "ageing": ("kind", "line", "unit"), "counts": ("unit", "place", "lot", "kept"), "public": ("metric", "subject"),
    "verdicts": ("id",), "doubts": ("kind", "place", "item", "purpose", "party"), "hours": ("pilot",), "notes": ("kind", "side", "line", "subject"), "trial": ("account", "unit"),
    "checks": ("id",), "lines": ("section", "line"), "measures": ("measure",), "parts": ("part",), "sales": ("item",), "margin": ("item",), "stock": ("item",),
    "within": ("part",), "members": ("member",), "lists": ("about",)}


def run(gaiap, *args):
    return subprocess.run([gaiap, *map(str, args)], capture_output=True, text=True, cwd=ROOT)


def close(gaiap, journal, policy, *args):
    done = run(gaiap, "close", journal, policy, *args)
    assert done.returncode == 0, f"{journal}: {done.stderr}"
    return json.loads(done.stdout)


def find(doc, path):
    here, name = doc, ""
    for part in path.split("/"):
        if isinstance(here, dict):
            here, name = here[part], part
        elif part.isdigit():
            here = here[int(part)]
        else:
            wanted = part.split("|")
            rows = [row for row in here if ["-" if row[k] is None else row[k] for k in KEYS[name]][:len(wanted)] == wanted]
            if not rows:
                return None
            assert len(rows) == 1, f"{path} names {len(rows)} rows"
            here = rows[0]
    return here


def told(compared):
    for path in sorted(CASES.glob("*/*expect.json")):
        expect = json.loads(path.read_text())
        if ("from" in expect) == compared:
            yield path, expect


def policy_of(path):
    return path.with_name(path.name.replace("expect", "policy"))


def mistakes(path, doc, values):
    for key, value in values.items():
        found = find(doc, key)
        if found != value:
            yield f"{path.relative_to(CASES)} {key}: by hand {value}, printed {found}"


def hand_worked(gaiap):
    sys.path.insert(0, str(CASES))
    import make
    for path, text in make.files().items():
        assert (CASES / path).read_text() == text, f"{path} is not what make.py writes"
    wrong, checked = [], 0
    for path, expect in told(False):
        wrong += mistakes(path, close(gaiap, path.parent / expect["journal"], policy_of(path)), expect["values"])
        checked += len(expect["values"])
    assert not wrong, "\n".join(wrong)
    return f"{checked} hand-worked numbers"


def compared_by_hand(gaiap):
    wrong, checked = [], 0
    with tempfile.TemporaryDirectory() as folder:
        for path, expect in told(True):
            pair = []
            for side in ("from", "to"):
                journal = json.loads((path.parent / f"{expect[side]}.expect.json").read_text())["journal"]
                done = run(gaiap, "close", path.parent / journal, path.parent / f"{expect[side]}.policy.json")
                pair.append(pathlib.Path(folder) / f"{side}.json")
                pair[-1].write_text(done.stdout)
            done = run(gaiap, "close", "--compare", *pair)
            assert done.returncode == 0, f"{path}: {done.stderr}"
            wrong += mistakes(path, json.loads(done.stdout), expect["values"])
            checked += len(expect["values"])
    assert not wrong, "\n".join(wrong)
    return f"{checked} hand-worked numbers"


def second_close(journal, policy):
    c = close_judgement.Judged(journal, policy)
    mine = {name: getattr(c, name)() for name in ("rules", "result", "liquidity", *close_judgement.SECTIONS, "verdicts", "doubts", "lists", "notes", "trial")}
    mine["status"], mine["reasons"] = c.status()
    return mine, c.failing()


def agrees(doc, journal, policy):
    mine, failing = second_close(journal, policy)
    theirs = {k: doc[k] for k in mine}
    theirs["reasons"] = [{**r, "names": sorted(r["names"])} if r["reason"] == "a-check-fails" else r for r in doc["reasons"]]
    wrong = list(differences(mine, theirs))
    checks = {row["id"]: row["holds"] for row in doc["checks"]}
    assert set(close_judgement.IDENTITIES) <= set(checks) and len(checks) == len(doc["checks"])
    return wrong + [f"/checks/{name}: holds is {holds}" for name, holds in checks.items() if holds == (name in failing)]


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
    for path, expect in told(False):
        journal, policy = path.parent / expect["journal"], policy_of(path)
        wrong = agrees(close(gaiap, journal, policy, "--refs", "all"), journal.read_text(), policy.read_text())
        assert not wrong, f"{path.relative_to(CASES)}\n" + "\n".join(wrong[:12])
        checked += 1
    return f"{checked} statements equal in full"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    gaiap = str(pathlib.Path(args[0]).resolve()) if args else "gaiap"
    for check in (hand_worked, compared_by_hand, agrees_with_second_close):
        print(f"{check.__name__}: {check(gaiap)}")


if __name__ == "__main__":
    main()
