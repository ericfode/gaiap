"""Build the public files that the ten days left behind, with the builder of examples/public, and hold the claims to the public log."""

import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent / "public"
BUILDER = HERE.parents[1] / "public/make.py"


def builder(path):
    spec = importlib.util.spec_from_file_location("public_files", path)
    made = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(made)
    made.ident = lambda name: "0" * 8 + hashlib.sha256(f"gaiap example {name}".encode()).hexdigest()[:24]
    return made


def files(path):
    made = builder(path)
    world = json.loads((HERE / "world.json").read_text())
    seen = [json.loads(row) for row in (HERE / "activity.ndjson").read_text().splitlines()]
    for claim in json.loads((HERE / "claims.json").read_text())["claims"]:
        if claim["truth"] is not None and int(claim["truth"]) != made.true_amount(claim, world, seen):
            raise ValueError(f"{claim['id']}: the log gives {made.true_amount(claim, world, seen)}, not {claim['truth']}")
    return made.build_all(world, seen)


def main(words):
    path = Path(words[0]) if words else BUILDER
    if not path.is_file():
        return print(f"The public files stay as they are: {path} is not here")
    found = files(path)
    for old in [*HERE.glob("20*"), HERE / "saved"]:
        shutil.rmtree(old, ignore_errors=True)
    for name, content in found.items():
        (HERE / name).parent.mkdir(parents=True, exist_ok=True)
        (HERE / name).write_bytes(content)
    print(f"{len(found)} public files agree with the log")


if __name__ == "__main__":
    main(sys.argv[1:])
