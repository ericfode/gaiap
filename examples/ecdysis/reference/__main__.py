"""Turns gaiap-ecdysis/1 exports into gaiap-event/1 events and a gaiap-policy/1 file, and lists what stays out."""
import json
import sys
from pathlib import Path

from events import convert
from rows import Refused, read


def main(*sources, target, entity):
    events, policy, left_out = convert([read(source) for source in sources], entity)
    out = Path(target)
    out.mkdir(parents=True, exist_ok=True)
    (out / "events.ndjson").write_text("".join(json.dumps(event, separators=(",", ":")) + "\n" for event in events))
    (out / "policy.json").write_text(json.dumps(policy, indent=1) + "\n")
    (out / "left-out.json").write_text(json.dumps(left_out, indent=1) + "\n")
    print(f"{len(events)} events from {len(sources)} export{'s' * (len(sources) > 1)}")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit("usage: python3 examples/ecdysis/reference ROWS.ndjson... OUT_DIR ENTITY")
    try:
        main(*sys.argv[1:-2], target=sys.argv[-2], entity=sys.argv[-1])
    except Refused as why:
        sys.exit(f"refused: {why}")
