"""Check gaiap close: python3 tests/close.py [path/to/gaiap] [--seeds N] [--only NAME]"""

import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CASES = ROOT / "examples" / "close"
KEYS = {
    "position": ("line",), "performance": ("line",), "cash": ("activity", "line"), "equity": ("line",), "funds": ("fund", "place", "lot"),
    "resources": ("item", "place"), "custody": ("item", "place", "lot", "party"), "values": ("item",), "outcomes": ("purpose", "metric"),
    "purposes": ("id",), "places": ("id",), "parties": ("id",), "effort": ("line", "unit"), "instruments": ("unit",),
    "open": ("kind", "line", "lot", "party"), "ageing": ("kind", "line", "unit"), "counts": ("unit", "place"), "public": ("metric", "subject"),
    "verdicts": ("id",), "doubts": ("kind", "place", "item", "purpose"), "notes": ("kind", "side", "line", "subject"), "trial": ("account", "unit"),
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
        rows = [row for row in here if "|".join("-" if row[k] is None else row[k] for k in KEYS[section]) == wanted]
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


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    gaiap = str(pathlib.Path(args[0]).resolve()) if args else "gaiap"
    for check in (hand_worked,):
        print(f"{check.__name__}: {check(gaiap)}")


if __name__ == "__main__":
    main()
