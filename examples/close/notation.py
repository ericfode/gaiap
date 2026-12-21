"""Short notation for hand-worked journals and policies in the Lantern world."""

import json

DAY = 86_400_000
DIMS = ("place", "item", "lot", "purpose", "actor", "party")


def end(text):
    account, *rest = text.split()
    out = {"account": account}
    for part in rest:
        key, value = part.split("=", 1)
        out[key] = None if value == "-" else value
    return out


def mv(amount, unit, source, target, basis="observed", clears=None):
    return {"unit": unit, "amount": str(amount), "from": end(source), "to": end(target), "basis": basis, "clears": clears}


def entry(key, kind, at, moves, seen=0, known=0, evidence=None, corrects=None, revision=1, entity="lantern", **dims):
    effective, observed, admitted = (None if t is None else str(t) for t in stamps(at, seen, known))
    return {"format": "gaiap-ledger/2", "entity": entity, "source": "books", "epoch": "s1", "id": key, "kind": kind,
            "effectiveMs": effective, "observedMs": observed, "admittedMs": admitted, "revision": revision, "corrects": corrects,
            "evidence": [f"proof-{key}"] if evidence is None else evidence, "at": dims, "moves": moves}


def stamps(at, seen, known):
    if at is None or seen is None or known is None:
        return at, seen, known
    observed = max(at, seen)
    return at, observed, max(observed, known)


def policy(to, known=None, start=0, entity="lantern", **fields):
    period = {"fromMs": str(start), "toMs": str(to), "knownByMs": str(to if known is None else known)}
    base = {"format": "gaiap-policy/1", "entity": entity, "period": period, "prior": None, "pools": "place", "materiality": "10000",
            "purposes": [], "places": [], "parties": [], "uses": [], "quotes": [], "baseline": None, "public": None}
    return {**base, **fields}


def purpose(key, parent=None, level="standing", aim="serve", goals=(), title=None, revisions=()):
    return {"id": key, "parent": parent, "title": title or key, "level": level, "aim": aim,
            "goals": [{"metric": m, "amount": str(a)} for m, a in goals], "revisions": list(revisions)}


def lines(entries):
    return "".join(json.dumps(e, separators=(",", ":")) + "\n" for e in entries)


def page(value):
    return json.dumps(value, indent=1) + "\n"
