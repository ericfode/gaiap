"""Hold every document that gaiap close prints to schema/statement-v1.schema.json"""

import json
import pathlib

from jsonschema import Draft202012Validator

SCHEMA = json.loads((pathlib.Path(__file__).resolve().parent.parent / "schema" / "statement-v1.schema.json").read_text())


def spelled(node):
    if isinstance(node, list):
        return [spelled(part) for part in node]
    if not isinstance(node, dict):
        return node
    if "$ref" in node:
        return spelled(SCHEMA["$defs"][node["$ref"].rsplit("/", 1)[1]])
    return {key: spelled(part) for key, part in node.items() if key != "$defs"}


WHOLE = spelled(SCHEMA)


def named(way, value):
    told = {key: way.get("properties", {}).get(key, {}) for key in ("format", "kind", "side")}
    return all(value.get(key) in rule.get("enum", [rule.get("const")]) for key, rule in told.items() if "enum" in rule or "const" in rule)


def resolved(node, value):
    while "anyOf" in node or "oneOf" in node:
        node = next(way for way in node.get("anyOf") or node["oneOf"] if named(way, value) and Draft202012Validator(way).is_valid(value))
    return node


def rows(node, value, path=()):
    if not isinstance(value, (dict, list)):
        return
    node = resolved(node, value)
    if isinstance(value, dict) and "properties" in node:
        yield path, node, value
        for key, inner in value.items():
            yield from rows(node["properties"][key], inner, (*path, key))
    elif isinstance(value, list) and "items" in node:
        for inner in value:
            yield from rows(node["items"], inner, (*path, "*"))


def misfits(doc, schema=None):
    for error in Draft202012Validator(schema or WHOLE).iter_errors(doc):
        while error.context:
            error = max(error.context, key=lambda inner: len(inner.absolute_path))
        yield f"{'/'.join(map(str, error.absolute_path))}: {error.message[:200]}"


def loose(node, row):
    check = Draft202012Validator(node)
    if check.is_valid({**row, "extra": None}):
        yield "takes a field too many"
    for key, value in row.items():
        if key != "merged" and check.is_valid({name: inner for name, inner in row.items() if name != key}):
            yield f"does not miss {key}"
        if node["properties"][key] != {"type": ["null", "array", "object"]} and check.is_valid({**row, key: 7}):
            yield f"takes a bare number for {key}"


def kind_of(path, row):
    return path, row.get("kind"), row.get("side") if path[:1] == ("notes",) else None, "merged" in row
