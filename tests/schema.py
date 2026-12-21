"""Validate the wire examples with a second implementation of JSON Schema."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator


root = Path(__file__).resolve().parents[1]
for name, files in [
    ("ledger", ["ecdysis/export.ndjson", "market/issuer.ndjson"]),
    ("capital", ["market/terms.json"]),
    ("dimensions", ["ecdysis/dimensions.ndjson"]),
    ("work", ["faction/work.json","faction/initiative.json","faction/allocation.json"]),
]:
    schema = json.loads((root / f"schema/{name}-v1.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    for file in files:
        data = (root / "examples" / file).read_text()
        for row in data.splitlines() if file.endswith(".ndjson") else [data]:
            value = json.loads(row)
            if name == "work":
                if isinstance(value, dict):
                    value = value["work"]
                validator.validate(value)
                if validator.is_valid([dict(value[0], extra="forbidden")]):
                    raise ValueError("unexpected work field accepted")
                continue
            validator.validate(value)
            if validator.is_valid(dict(value, extra="forbidden")):
                raise ValueError("unexpected field accepted")
        print(f"Valid {file}")
